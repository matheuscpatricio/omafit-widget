import hashlib
import logging
import os
import shutil
import tempfile
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Optional, Tuple

import numpy as np
import requests
from PIL import Image
from rq import get_current_job

from .config import settings
from .image_url_allowlist import is_allowed_tryon_image_url
from .storage import persist_output_image

_PIPELINE = None
_PIPELINE_META: dict[str, Any] = {
    "torch_compile_enabled": False,
    "torch_compile_mode": None,
    "inference_dtype": None,
    "warmed_up": False,
}
_GARMENT_PREP_MEMORY_CACHE: "OrderedDict[str, Tuple[np.ndarray, np.ndarray]]" = OrderedDict()
# RAM-only short-TTL cache for shopper person preprocessing (never written to disk for privacy/LGPD).
# Stores (expires_at_monotonic, person_np, person_pose_img_resized, person_seg_pred).
_PERSON_PREP_MEMORY_CACHE: "OrderedDict[str, Tuple[float, np.ndarray, np.ndarray, np.ndarray]]" = OrderedDict()
_SHA256_HEX_CHARS = set("0123456789abcdef")


def _normalize_person_hash(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    cleaned = value.strip().lower()
    if len(cleaned) == 64 and all(ch in _SHA256_HEX_CHARS for ch in cleaned):
        return cleaned
    return None


def _canonicalize_person_url(url: str) -> str:
    raw = (url or "").strip()
    if not raw:
        return ""
    return raw.split("?", 1)[0].split("#", 1)[0]


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _build_person_prep_cache_key(
    person_url: str,
    model_image_hash: Optional[str],
    input_shape: Optional[Tuple[int, int]] = None,
) -> Optional[str]:
    normalized_hash = _normalize_person_hash(model_image_hash)
    identity = f"sha256:{normalized_hash}" if normalized_hash else f"url:{_canonicalize_person_url(person_url)}"
    if identity in {"sha256:", "url:"}:
        return None
    shape_token = f"{input_shape[0]}x{input_shape[1]}" if input_shape else "default"
    raw = f"person_prep_v1|{identity}|{shape_token}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _load_person_prep_cache(
    cache_key: Optional[str],
    *,
    now: Optional[float] = None,
) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    if not cache_key or not settings.enable_person_prep_cache or settings.person_prep_memory_cache_size <= 0:
        return None
    entry = _PERSON_PREP_MEMORY_CACHE.get(cache_key)
    if entry is None:
        return None
    expires_at, person_np, person_pose_img, person_seg_pred = entry
    current = time.monotonic() if now is None else now
    if current >= expires_at:
        _PERSON_PREP_MEMORY_CACHE.pop(cache_key, None)
        return None
    _PERSON_PREP_MEMORY_CACHE.move_to_end(cache_key)
    return person_np, person_pose_img, person_seg_pred


def _save_person_prep_cache(
    cache_key: Optional[str],
    person_np: np.ndarray,
    person_pose_img: np.ndarray,
    person_seg_pred: np.ndarray,
    *,
    now: Optional[float] = None,
) -> None:
    if (
        not cache_key
        or not settings.enable_person_prep_cache
        or settings.person_prep_memory_cache_size <= 0
        or settings.person_prep_cache_ttl_seconds <= 0
    ):
        return
    current = time.monotonic() if now is None else now
    expires_at = current + float(settings.person_prep_cache_ttl_seconds)
    _PERSON_PREP_MEMORY_CACHE[cache_key] = (
        expires_at,
        person_np,
        person_pose_img,
        person_seg_pred,
    )
    _PERSON_PREP_MEMORY_CACHE.move_to_end(cache_key)
    while len(_PERSON_PREP_MEMORY_CACHE) > settings.person_prep_memory_cache_size:
        _PERSON_PREP_MEMORY_CACHE.popitem(last=False)

_HTTP_SESSION: Optional[requests.Session] = None
_LOGGER = logging.getLogger("omafit.tryon.worker")


def _get_session() -> requests.Session:
    global _HTTP_SESSION
    if _HTTP_SESSION is None:
        _HTTP_SESSION = requests.Session()
    return _HTTP_SESSION


def _set_job_meta(**kwargs) -> None:
    job = get_current_job()
    if not job:
        return
    job.meta.update(kwargs)
    job.save_meta()


def _update_stage(stage: str, timings: Optional[dict] = None, **extra_meta) -> None:
    payload = {"status": "processing", "stage": stage}
    if timings is not None:
        payload["timings"] = timings
    payload.update(extra_meta)
    _set_job_meta(**payload)


def _download_image(url: str, target_path: Path) -> dict:
    if not is_allowed_tryon_image_url(url):
        raise ValueError("Image URL is not allowed")
    started = time.perf_counter()
    session = _get_session()
    response = session.get(url, timeout=60, allow_redirects=False)
    if 300 <= response.status_code < 400:
        raise ValueError("Image URL redirects are not allowed")
    response.raise_for_status()
    target_path.write_bytes(response.content)
    elapsed = round(time.perf_counter() - started, 3)
    return {
        "url": url,
        "bytes": len(response.content),
        "status_code": response.status_code,
        "content_type": response.headers.get("content-type"),
        "seconds": elapsed,
    }


def _build_cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
    suffix = Path(url.split("?", 1)[0]).suffix or ".img"
    return settings.download_cache_dir / f"{digest}{suffix.lower()}"


def _is_cache_fresh(path: Path) -> bool:
    if not path.exists():
        return False
    ttl_seconds = max(settings.download_cache_ttl_seconds, 0)
    if ttl_seconds == 0:
        return True
    age_seconds = time.time() - path.stat().st_mtime
    return age_seconds <= ttl_seconds


def _download_cached_garment(url: str, target_path: Path) -> dict:
    cache_path = _build_cache_path(url)
    started = time.perf_counter()

    if _is_cache_fresh(cache_path):
        shutil.copy2(cache_path, target_path)
        elapsed = round(time.perf_counter() - started, 3)
        return {
            "url": url,
            "bytes": cache_path.stat().st_size,
            "status_code": 200,
            "content_type": None,
            "seconds": elapsed,
            "cache_hit": True,
        }

    download_result = _download_image(url, cache_path)
    shutil.copy2(cache_path, target_path)
    download_result["cache_hit"] = False
    return download_result


def _download_images_parallel(
    person_url: str,
    garment_url: str,
    person_path: Path,
    garment_path: Path,
    *,
    skip_person_download: bool = False,
    skip_garment_download: bool = False,
) -> dict:
    """Baixa pessoa e roupa em paralelo, pulando o download quando o tensor já está em cache."""
    def _skipped(url: str) -> dict:
        return {
            "url": url,
            "bytes": 0,
            "status_code": 200,
            "content_type": None,
            "seconds": 0.0,
            "cache_hit": True,
            "skipped_for_prep_cache": True,
        }

    if skip_person_download and skip_garment_download:
        return {"person": _skipped(person_url), "garment": _skipped(garment_url)}
    if skip_garment_download:
        return {"person": _download_image(person_url, person_path), "garment": _skipped(garment_url)}
    if skip_person_download:
        return {"person": _skipped(person_url), "garment": _download_cached_garment(garment_url, garment_path)}

    results = {}
    with ThreadPoolExecutor(max_workers=2) as ex:
        futures = {
            ex.submit(_download_image, person_url, person_path): "person",
            ex.submit(_download_cached_garment, garment_url, garment_path): "garment",
        }
        for fut in as_completed(futures):
            label = futures[fut]
            results[label] = fut.result()
    return results


def _build_garment_prep_cache_key(
    garment_url: str,
    category: str,
    garment_photo_type: str = "model",
    input_shape: Optional[Tuple[int, int]] = None,
) -> str:
    shape_str = f"{input_shape[0]}x{input_shape[1]}" if input_shape else "default"
    raw = f"v1|{garment_url.strip()}|{category.strip()}|{garment_photo_type.strip()}|{shape_str}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _garment_prep_disk_path(cache_key: str) -> Path:
    return settings.garment_prep_cache_dir / f"{cache_key}.npz"


def _put_garment_prep_memory(cache_key: str, garment_img: np.ndarray, garment_pose_img: np.ndarray) -> None:
    max_items = settings.garment_prep_memory_cache_size
    if max_items <= 0:
        return
    _GARMENT_PREP_MEMORY_CACHE[cache_key] = (garment_img, garment_pose_img)
    _GARMENT_PREP_MEMORY_CACHE.move_to_end(cache_key)
    while len(_GARMENT_PREP_MEMORY_CACHE) > max_items:
        _GARMENT_PREP_MEMORY_CACHE.popitem(last=False)


def _load_garment_prep_cache(cache_key: str) -> Optional[Tuple[np.ndarray, np.ndarray]]:
    if not settings.enable_garment_prep_cache:
        return None

    in_mem = _GARMENT_PREP_MEMORY_CACHE.get(cache_key)
    if in_mem is not None:
        _GARMENT_PREP_MEMORY_CACHE.move_to_end(cache_key)
        return in_mem

    disk_path = _garment_prep_disk_path(cache_key)
    if not _is_cache_fresh(disk_path):
        return None

    try:
        with np.load(disk_path) as data:
            garment_img = np.array(data["garment_image_processed"], copy=True)
            garment_pose_img = np.array(data["garment_pose_img"], copy=True)
        _put_garment_prep_memory(cache_key, garment_img, garment_pose_img)
        return garment_img, garment_pose_img
    except Exception as exc:
        _LOGGER.warning("Failed to read garment prep cache %s: %s", disk_path, exc)
        return None


def _save_garment_prep_cache(
    cache_key: str,
    garment_img: np.ndarray,
    garment_pose_img: np.ndarray,
) -> None:
    if not settings.enable_garment_prep_cache:
        return

    _put_garment_prep_memory(cache_key, garment_img, garment_pose_img)
    disk_path = _garment_prep_disk_path(cache_key)
    tmp_path = disk_path.with_name(f"{disk_path.stem}.{os.getpid()}.tmp.npz")
    try:
        settings.garment_prep_cache_dir.mkdir(parents=True, exist_ok=True)
        np.savez(
            tmp_path,
            garment_image_processed=garment_img,
            garment_pose_img=garment_pose_img,
        )
        tmp_path.replace(disk_path)
    except Exception as exc:
        _LOGGER.warning("Failed to persist garment prep cache %s: %s", disk_path, exc)
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def _apply_gpu_optimizations(pipeline: Any, torch_mod: Any) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "torch_compile_enabled": False,
        "torch_compile_mode": None,
        "inference_dtype": str(getattr(pipeline, "inference_dtype", "unknown")),
        "warmed_up": False,
    }

    is_cuda = torch_mod.cuda.is_available() and getattr(getattr(pipeline, "device", None), "type", "") == "cuda"
    if is_cuda and settings.prefer_bfloat16 and torch_mod.cuda.is_bf16_supported():
        if getattr(pipeline, "inference_dtype", None) != torch_mod.bfloat16:
            pipeline.inference_dtype = torch_mod.bfloat16
            if hasattr(pipeline, "tryon_model"):
                pipeline.tryon_model.to(pipeline.device, dtype=torch_mod.bfloat16).eval()
        meta["inference_dtype"] = str(pipeline.inference_dtype)

    if is_cuda and settings.enable_torch_compile and hasattr(torch_mod, "compile"):
        tryon_model = getattr(pipeline, "tryon_model", None)
        if tryon_model is not None and hasattr(tryon_model, "forward_for_cfg"):
            try:
                tryon_model.forward_for_cfg = torch_mod.compile(
                    tryon_model.forward_for_cfg,
                    mode=settings.torch_compile_mode,
                )
                meta["torch_compile_enabled"] = True
                meta["torch_compile_mode"] = settings.torch_compile_mode
                _LOGGER.info(
                    "Enabled torch.compile on tryon_model.forward_for_cfg (mode=%s, dtype=%s)",
                    settings.torch_compile_mode,
                    meta["inference_dtype"],
                )
            except Exception as exc:
                _LOGGER.warning("torch.compile failed; falling back to eager mode: %s", exc)

    return meta


def _load_pipeline():
    global _PIPELINE, _PIPELINE_META
    started = time.perf_counter()
    cache_hit = _PIPELINE is not None
    if _PIPELINE is None:
        import torch
        from fashn_vton import TryOnPipeline

        if torch.cuda.is_available():
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            torch.backends.cudnn.benchmark = True

        _PIPELINE = TryOnPipeline(weights_dir=str(settings.weights_dir))
        _PIPELINE_META = _apply_gpu_optimizations(_PIPELINE, torch)
    return _PIPELINE, round(time.perf_counter() - started, 3), cache_hit


def warmup_pipeline() -> float:
    """Executa 1 passo dummy na GPU para concluir o JIT do torch.compile antes do primeiro job real."""
    if not settings.enable_pipeline_warmup:
        return 0.0

    started = time.perf_counter()
    pipeline, _, _ = _load_pipeline()
    if _PIPELINE_META.get("warmed_up"):
        return 0.0

    try:
        import torch

        if not torch.cuda.is_available():
            return 0.0

        tryon_model = getattr(pipeline, "tryon_model", None)
        if tryon_model is None or not hasattr(pipeline, "_sample"):
            return 0.0

        device = pipeline.device
        dtype = pipeline.inference_dtype
        h, w = tryon_model.input_shape
        dummy_rgb = torch.zeros((1, 3, h, w), dtype=dtype, device=device)
        dummy_pose = torch.zeros((1, 1, h, w), dtype=dtype, device=device)
        dummy_cat = torch.tensor([1], device=device)
        pipeline._sample(
            ca_images=dummy_rgb,
            garment_images=dummy_rgb,
            person_poses=dummy_pose,
            garment_poses=dummy_pose,
            garment_categories=dummy_cat,
            num_timesteps=2,
            use_tqdm=False,
        )
        torch.cuda.synchronize()
        _PIPELINE_META["warmed_up"] = True
        elapsed = round(time.perf_counter() - started, 3)
        _LOGGER.info("Pipeline warmup completed in %.3fs", elapsed)
        return elapsed
    except Exception as exc:
        _LOGGER.warning("Pipeline warmup skipped due to error: %s", exc)
        return round(time.perf_counter() - started, 3)


def _supports_cached_garment_inference(pipeline: Any) -> bool:
    required_attrs = (
        "pre_resize",
        "pose_model",
        "hp_model",
        "resize_pad_fn",
        "tryon_model",
        "_sample",
        "CATEGORY_TO_LABEL",
    )
    return all(hasattr(pipeline, attr) for attr in required_attrs)



def _prepare_model_input_tensor(
    img: np.ndarray,
    *,
    numpy_to_torch_fn: Any,
    normalize_fn: Any,
    device: Any,
    dtype: Any,
) -> Any:
    """Convert HxW grayscale pose maps to (1,1,H,W) and HxWx3 RGB images to (1,3,H,W)."""
    t = numpy_to_torch_fn(img).repeat(1, 1, 1, 1)
    t = normalize_fn(t)
    return t.to(device=device, dtype=dtype)


def _run_inference_with_garment_cache(
    pipeline: Any,
    *,
    person_image: Optional[Image.Image],
    garment_image: Optional[Image.Image],
    garment_url: str,
    category: str,
    num_timesteps: int,
    garment_photo_type: str = "model",
    guidance_scale: float = 1.5,
    skip_cfg_last_n_steps: int = 1,
    seed: int = 42,
    segmentation_free: bool = True,
    preloaded_person_prep: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]] = None,
    person_cache_key: Optional[str] = None,
    preloaded_garment_prep: Optional[Tuple[np.ndarray, np.ndarray]] = None,
    garment_cache_key: Optional[str] = None,
) -> Tuple[Any, dict[str, Any]]:
    details: dict[str, Any] = {
        "person_prep_cache_hit": False,
        "garment_prep_cache_hit": False,
        "person_prep_seconds": 0.0,
        "garment_prep_seconds": 0.0,
        "sampling_seconds": 0.0,
        "peak_vram_mb": None,
    }

    if (
        (not settings.enable_garment_prep_cache and not settings.enable_person_prep_cache)
        or not _supports_cached_garment_inference(pipeline)
    ):
        if person_image is None:
            raise RuntimeError("person_image is required when prep cache is unavailable")
        if garment_image is None:
            raise RuntimeError("garment_image is required when garment prep cache is unavailable")
        sampling_started = time.perf_counter()
        result = pipeline(
            person_image,
            garment_image,
            category=category,
            num_timesteps=num_timesteps,
        )
        details["sampling_seconds"] = round(time.perf_counter() - sampling_started, 3)
        return result, details

    import cv2
    import torch
    from fashn_human_parser import CATEGORY_TO_BODY_COVERAGE
    from fashn_vton.dwpose import draw_pose
    from fashn_vton.pipeline import PipelineOutput
    from fashn_vton.preprocessing import (
        BODY_COVERAGE_TO_FASHN_LABELS,
        FASHN_LABELS_TO_IDS,
        create_clothing_agnostic_image,
        create_garment_image,
    )
    from fashn_vton.utils import (
        get_dummy_dw_keypoints,
        normalize_uint8_to_neg1_1,
        numpy_to_torch,
    )

    with torch.inference_mode():
        torch.manual_seed(seed)
        if pipeline.device.type == "cuda":
            torch.cuda.manual_seed_all(seed)
        np.random.seed(seed)

        body_coverage = CATEGORY_TO_BODY_COVERAGE.get(category)
        labels_to_segment = BODY_COVERAGE_TO_FASHN_LABELS.get(body_coverage)
        labels_to_segment_indices = [FASHN_LABELS_TO_IDS[label] for label in labels_to_segment]

        if pipeline.device.type == "cuda" and hasattr(torch.cuda, "reset_peak_memory_stats"):
            try:
                torch.cuda.reset_peak_memory_stats(pipeline.device)
            except Exception:
                pass

        person_started = time.perf_counter()
        cached_person = preloaded_person_prep or _load_person_prep_cache(person_cache_key)
        if cached_person is not None:
            person_np, person_pose_img, person_seg_pred = cached_person
            details["person_prep_cache_hit"] = True
        else:
            if person_image is None:
                raise RuntimeError("person_image is required on person prep cache miss")
            person_resized = pipeline.pre_resize(person_image, allow_upsampling=False)
            person_np = np.array(person_resized)
            person_pose = pipeline.pose_model(person_np[..., ::-1])
            person_pose_raw = draw_pose(person_pose, person_np.shape[0], person_np.shape[1], grayscale=True)
            person_pose_img = pipeline.resize_pad_fn(person_pose_raw, interpolation=cv2.INTER_NEAREST_EXACT)
            person_seg_pred = pipeline.hp_model.predict(person_np)
            _save_person_prep_cache(person_cache_key, person_np, person_pose_img, person_seg_pred)

        ca_image = create_clothing_agnostic_image(
            img_np=person_np.copy(),
            seg_pred=person_seg_pred.copy(),
            labels_to_segment_indices=labels_to_segment_indices.copy(),
            body_coverage=body_coverage,
            disable_masking=segmentation_free,
            logger=pipeline.logger,
        )
        ca_image = pipeline.resize_pad_fn(ca_image, mem_padding=True)
        details["person_prep_seconds"] = round(time.perf_counter() - person_started, 3)

        garment_started = time.perf_counter()
        input_shape = tuple(pipeline.tryon_model.input_shape)
        cache_key = garment_cache_key or _build_garment_prep_cache_key(
            garment_url, category, garment_photo_type, input_shape
        )
        cached_garment = preloaded_garment_prep or _load_garment_prep_cache(cache_key)

        if cached_garment is not None:
            garment_image_processed, garment_pose_img = cached_garment
            details["garment_prep_cache_hit"] = True
        else:
            if garment_image is None:
                raise RuntimeError("garment_image is required on garment prep cache miss")
            garment_resized = pipeline.pre_resize(garment_image, allow_upsampling=False)
            garment_np = np.array(garment_resized)
            garment_pose = (
                get_dummy_dw_keypoints()
                if garment_photo_type == "flat-lay"
                else pipeline.pose_model(garment_np[..., ::-1])
            )
            garment_pose_img = draw_pose(garment_pose, garment_np.shape[0], garment_np.shape[1], grayscale=True)
            garment_seg_pred = pipeline.hp_model.predict(garment_np)
            garment_image_processed = create_garment_image(
                img_np=garment_np,
                seg_pred=garment_seg_pred,
                labels_to_segment_indices=labels_to_segment_indices.copy(),
                disable_masking=garment_photo_type == "flat-lay",
            )
            garment_image_processed = pipeline.resize_pad_fn(garment_image_processed)
            garment_pose_img = pipeline.resize_pad_fn(garment_pose_img, interpolation=cv2.INTER_NEAREST_EXACT)
            _save_garment_prep_cache(cache_key, garment_image_processed, garment_pose_img)

        details["garment_prep_seconds"] = round(time.perf_counter() - garment_started, 3)

        def _prepare_tensor(img: np.ndarray) -> torch.Tensor:
            return _prepare_model_input_tensor(
                img,
                numpy_to_torch_fn=numpy_to_torch,
                normalize_fn=normalize_uint8_to_neg1_1,
                device=pipeline.device,
                dtype=pipeline.inference_dtype,
            )

        ca_tensor = _prepare_tensor(ca_image)
        garment_tensor = _prepare_tensor(garment_image_processed)
        person_pose_tensor = _prepare_tensor(person_pose_img)
        garment_pose_tensor = _prepare_tensor(garment_pose_img)
        garment_categories = torch.tensor([pipeline.CATEGORY_TO_LABEL[category]], device=pipeline.device)

        sampling_started = time.perf_counter()
        images = pipeline._sample(
            ca_images=ca_tensor,
            garment_images=garment_tensor,
            person_poses=person_pose_tensor,
            garment_poses=garment_pose_tensor,
            garment_categories=garment_categories,
            num_timesteps=num_timesteps,
            guidance_scale=guidance_scale,
            skip_cfg_last_n_steps=skip_cfg_last_n_steps,
            use_tqdm=False,
        )
        images = [pipeline.resize_pad_fn.unpad(img) for img in images]
        details["sampling_seconds"] = round(time.perf_counter() - sampling_started, 3)
        if pipeline.device.type == "cuda" and hasattr(torch.cuda, "max_memory_allocated"):
            try:
                details["peak_vram_mb"] = round(torch.cuda.max_memory_allocated(pipeline.device) / (1024 * 1024), 1)
            except Exception:
                pass

        return PipelineOutput(images=images), details


def _save_output_image(image: Image.Image, temp_dir: Path) -> Path:
    fmt = settings.output_image_format
    if fmt == "jpeg":
        output_path = temp_dir / "output.jpg"
        image.convert("RGB").save(
            output_path,
            format="JPEG",
            quality=settings.output_image_quality,
            subsampling=0,
        )
        return output_path
    if fmt == "webp":
        output_path = temp_dir / "output.webp"
        image.convert("RGB").save(
            output_path,
            format="WEBP",
            quality=settings.output_image_quality,
            method=4,
        )
        return output_path

    output_path = temp_dir / "output.png"
    image.save(output_path, format="PNG", compress_level=1)
    return output_path


def run_tryon_job(
    *,
    person_image_url: str,
    garment_image_url: str,
    category: str,
    session_id: Optional[str] = None,
    public_id: Optional[str] = None,
    model_image_hash: Optional[str] = None,
    num_timesteps: Optional[int] = None,
) -> dict:
    job = get_current_job()
    job_id = job.id if job else "manual-run"
    start = time.perf_counter()
    timings = {
        "download_person_seconds": 0.0,
        "download_garment_seconds": 0.0,
        "download_total_seconds": 0.0,
        "person_image_bytes": 0,
        "garment_image_bytes": 0,
        "garment_cache_hit": False,
        "garment_prep_cache_hit": False,
        "decode_seconds": 0.0,
        "pipeline_load_seconds": 0.0,
        "pipeline_cache_hit": False,
        "person_prep_seconds": 0.0,
        "garment_prep_seconds": 0.0,
        "sampling_seconds": 0.0,
        "inference_seconds": 0.0,
        "save_output_seconds": 0.0,
        "persist_output_seconds": 0.0,
        "total_seconds": 0.0,
        "torch_compile_enabled": bool(_PIPELINE_META.get("torch_compile_enabled")),
        "inference_dtype": _PIPELINE_META.get("inference_dtype"),
    }
    _set_job_meta(
        status="processing",
        stage="queued",
        session_id=session_id,
        public_id=public_id,
        started_at=time.time(),
        timings=timings,
    )
    _LOGGER.info(
        "[tryon-job:%s] started category=%s session_id=%s public_id=%s",
        job_id,
        category,
        session_id or "-",
        public_id or "-",
    )

    try:
        with tempfile.TemporaryDirectory(prefix="omafit-tryon-") as temp_dir:
            temp_path = Path(temp_dir)
            person_path = temp_path / "person.png"
            garment_path = temp_path / "garment.png"

            _update_stage("loading_pipeline", timings=timings)
            pipeline, pipeline_load_seconds, pipeline_cache_hit = _load_pipeline()
            timings["pipeline_load_seconds"] = pipeline_load_seconds
            timings["pipeline_cache_hit"] = pipeline_cache_hit
            timings["torch_compile_enabled"] = bool(_PIPELINE_META.get("torch_compile_enabled"))
            timings["inference_dtype"] = _PIPELINE_META.get("inference_dtype")

            effective_num_timesteps = num_timesteps if num_timesteps is not None else settings.num_timesteps
            timings["num_timesteps"] = effective_num_timesteps
            input_shape = tuple(pipeline.tryon_model.input_shape) if hasattr(pipeline, "tryon_model") else None
            garment_cache_key = _build_garment_prep_cache_key(
                garment_image_url, category, "model", input_shape
            )
            preloaded_garment_prep = (
                _load_garment_prep_cache(garment_cache_key)
                if settings.enable_garment_prep_cache and _supports_cached_garment_inference(pipeline)
                else None
            )

            _update_stage("downloading", timings=timings)
            download_started = time.perf_counter()
            download_results = _download_images_parallel(
                person_image_url,
                garment_image_url,
                person_path,
                garment_path,
                skip_person_download=False,
                skip_garment_download=preloaded_garment_prep is not None,
            )
            # Cache identity comes from the downloaded bytes, never from a client-supplied hash.
            person_content_hash = _file_sha256(person_path)
            person_cache_key = _build_person_prep_cache_key(
                person_image_url, person_content_hash, input_shape
            )
            preloaded_person_prep = (
                _load_person_prep_cache(person_cache_key)
                if settings.enable_person_prep_cache and _supports_cached_garment_inference(pipeline)
                else None
            )
            timings["download_total_seconds"] = round(time.perf_counter() - download_started, 3)
            timings["download_person_seconds"] = download_results.get("person", {}).get("seconds", 0.0)
            timings["download_garment_seconds"] = download_results.get("garment", {}).get("seconds", 0.0)
            timings["person_image_bytes"] = download_results.get("person", {}).get("bytes", 0)
            timings["garment_image_bytes"] = download_results.get("garment", {}).get("bytes", 0)
            timings["garment_cache_hit"] = bool(download_results.get("garment", {}).get("cache_hit"))
            _LOGGER.info(
                "[tryon-job:%s] download person=%.3fs garment=%.3fs total=%.3fs garment_cache_hit=%s prep_preloaded=%s",
                job_id,
                timings["download_person_seconds"],
                timings["download_garment_seconds"],
                timings["download_total_seconds"],
                timings["garment_cache_hit"],
                preloaded_garment_prep is not None,
            )

            _update_stage("decoding", timings=timings)
            decode_started = time.perf_counter()
            person_image = (
                None if preloaded_person_prep is not None else Image.open(person_path).convert("RGB")
            )
            garment_image = (
                None if preloaded_garment_prep is not None else Image.open(garment_path).convert("RGB")
            )
            timings["decode_seconds"] = round(time.perf_counter() - decode_started, 3)

            _update_stage("inferencing", timings=timings)
            inference_start = time.perf_counter()
            result, inference_details = _run_inference_with_garment_cache(
                pipeline,
                person_image=person_image,
                garment_image=garment_image,
                garment_url=garment_image_url,
                category=category,
                num_timesteps=effective_num_timesteps,
                preloaded_person_prep=preloaded_person_prep,
                person_cache_key=person_cache_key,
                preloaded_garment_prep=preloaded_garment_prep,
                garment_cache_key=garment_cache_key,
            )
            timings["inference_seconds"] = round(time.perf_counter() - inference_start, 3)
            timings["person_prep_cache_hit"] = bool(inference_details.get("person_prep_cache_hit"))
            timings["garment_prep_cache_hit"] = bool(inference_details.get("garment_prep_cache_hit"))
            timings["person_prep_seconds"] = float(inference_details.get("person_prep_seconds", 0.0))
            timings["garment_prep_seconds"] = float(inference_details.get("garment_prep_seconds", 0.0))
            timings["sampling_seconds"] = float(inference_details.get("sampling_seconds", 0.0))
            timings["peak_vram_mb"] = inference_details.get("peak_vram_mb")
            _LOGGER.info(
                "[tryon-job:%s] inference=%.3fs (person_prep=%.3fs garment_prep=%.3fs sampling=%.3fs) person_prep_hit=%s garment_prep_hit=%s peak_vram_mb=%s compile=%s dtype=%s steps=%s",
                job_id,
                timings["inference_seconds"],
                timings["person_prep_seconds"],
                timings["garment_prep_seconds"],
                timings["sampling_seconds"],
                timings["person_prep_cache_hit"],
                timings["garment_prep_cache_hit"],
                timings["peak_vram_mb"],
                timings["torch_compile_enabled"],
                timings["inference_dtype"],
                effective_num_timesteps,
            )

            _update_stage("saving_output", timings=timings)
            save_started = time.perf_counter()
            output_path = _save_output_image(result.images[0], temp_path)
            timings["save_output_seconds"] = round(time.perf_counter() - save_started, 3)

            _update_stage("persisting_output", timings=timings)
            persist_started = time.perf_counter()
            result_url = persist_output_image(output_path, job_id)
            timings["persist_output_seconds"] = round(time.perf_counter() - persist_started, 3)
            timings["total_seconds"] = round(time.perf_counter() - start, 3)
            _LOGGER.info(
                "[tryon-job:%s] persist=%.3fs save=%.3fs total=%.3fs result_url=%s",
                job_id,
                timings["persist_output_seconds"],
                timings["save_output_seconds"],
                timings["total_seconds"],
                result_url,
            )

            _set_job_meta(
                status="completed",
                stage="completed",
                result_url=result_url,
                timings=timings,
                completed_at=time.time(),
            )

            return {
                "result_url": result_url,
                "timings": timings,
            }
    except Exception as exc:
        timings["total_seconds"] = round(time.perf_counter() - start, 3)
        _set_job_meta(
            status="failed",
            stage="failed",
            error=str(exc),
            timings=timings,
            completed_at=time.time(),
        )
        _LOGGER.exception("[tryon-job:%s] failed after %.3fs", job_id, timings["total_seconds"])
        raise
