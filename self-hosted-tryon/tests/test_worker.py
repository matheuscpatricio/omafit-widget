import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Allow unit testing without rq/requests/boto3 installed in minimal CI environments.
if "rq" not in sys.modules:
    rq_stub = types.ModuleType("rq")
    rq_stub.get_current_job = lambda: None
    sys.modules["rq"] = rq_stub
if "boto3" not in sys.modules:
    sys.modules["boto3"] = types.ModuleType("boto3")
if "requests" not in sys.modules:
    req_stub = types.ModuleType("requests")
    req_stub.Session = object
    sys.modules["requests"] = req_stub

from app import config as config_mod  # noqa: E402
from app import worker as worker_mod  # noqa: E402


def _make_settings(tmp_path: Path, **overrides) -> config_mod.Settings:
    defaults = dict(
        auth_token="test-token",
        num_timesteps=15,
        worker_concurrency=2,
        redis_url="redis://localhost:6379/0",
        queue_name="tryon",
        host="0.0.0.0",
        port=8000,
        public_base_url="http://localhost:8000",
        output_storage_backend="local",
        outputs_dir=tmp_path / "outputs",
        weights_dir=tmp_path / "weights",
        download_cache_dir=tmp_path / "cache" / "downloads",
        garment_prep_cache_dir=tmp_path / "cache" / "garment_prep",
        garment_prep_memory_cache_size=2,
        enable_garment_prep_cache=True,
        enable_person_prep_cache=True,
        person_prep_cache_ttl_seconds=1800,
        person_prep_memory_cache_size=2,
        enable_torch_compile=True,
        torch_compile_mode="reduce-overhead",
        enable_pipeline_warmup=True,
        prefer_bfloat16=True,
        output_image_format="jpeg",
        output_image_quality=92,
        job_timeout=900,
        result_ttl=86400,
        download_cache_ttl_seconds=3600,
        supabase_url="",
        supabase_service_role_key="",
        supabase_output_bucket="tryon-images",
        supabase_output_prefix="self-hosted-results",
        s3_bucket_name="",
        s3_region="",
        s3_access_key_id="",
        s3_secret_access_key="",
        s3_endpoint_url="",
        s3_public_base_url="",
        s3_output_prefix="self-hosted-results",
    )
    defaults.update(overrides)
    for key in ("outputs_dir", "weights_dir", "download_cache_dir", "garment_prep_cache_dir"):
        defaults[key].mkdir(parents=True, exist_ok=True)
    return config_mod.Settings(**defaults)


class WorkerOptimizationTests(unittest.TestCase):
    def test_garment_prep_cache_memory_disk_and_lru(self):
        with tempfile.TemporaryDirectory() as td:
            test_settings = _make_settings(Path(td), garment_prep_memory_cache_size=2)
            with patch.object(worker_mod, "settings", test_settings):
                worker_mod._GARMENT_PREP_MEMORY_CACHE.clear()

                k1 = worker_mod._build_garment_prep_cache_key("https://cdn.shop.com/a.jpg", "tops", "model", (576, 384))
                k2 = worker_mod._build_garment_prep_cache_key("https://cdn.shop.com/b.jpg", "tops", "model", (576, 384))
                k3 = worker_mod._build_garment_prep_cache_key("https://cdn.shop.com/c.jpg", "bottoms", "model", (576, 384))

                g1 = np.full((8, 8, 3), 11, dtype=np.uint8)
                p1 = np.full((8, 8, 3), 22, dtype=np.uint8)
                worker_mod._save_garment_prep_cache(k1, g1, p1)
                worker_mod._save_garment_prep_cache(k2, g1 + 1, p1 + 1)
                worker_mod._save_garment_prep_cache(k3, g1 + 2, p1 + 2)

                self.assertNotIn(k1, worker_mod._GARMENT_PREP_MEMORY_CACHE)
                self.assertIn(k2, worker_mod._GARMENT_PREP_MEMORY_CACHE)
                self.assertIn(k3, worker_mod._GARMENT_PREP_MEMORY_CACHE)

                loaded = worker_mod._load_garment_prep_cache(k1)
                self.assertIsNotNone(loaded)
                self.assertTrue(np.array_equal(loaded[0], g1))
                self.assertTrue(np.array_equal(loaded[1], p1))
                self.assertIn(k1, worker_mod._GARMENT_PREP_MEMORY_CACHE)

    def test_apply_gpu_optimizations_bf16_and_torch_compile(self):
        with tempfile.TemporaryDirectory() as td:
            test_settings = _make_settings(Path(td), enable_torch_compile=True, prefer_bfloat16=True)
            compiled_calls = []

            class DummyModel:
                def __init__(self):
                    self.moved_to = None

                def to(self, device, dtype=None):
                    self.moved_to = (device, dtype)
                    return self

                def eval(self):
                    return self

                def forward_for_cfg(self, *args, **kwargs):
                    return {"v_c": 1, "v_u": 0}

            fake_torch = types.SimpleNamespace(
                bfloat16="bf16",
                float32="fp32",
                cuda=types.SimpleNamespace(
                    is_available=lambda: True,
                    is_bf16_supported=lambda: True,
                ),
                compile=lambda fn, mode=None: (compiled_calls.append(mode) or fn),
            )
            pipeline = SimpleNamespace(
                device=SimpleNamespace(type="cuda"),
                inference_dtype="fp32",
                tryon_model=DummyModel(),
            )

            with patch.object(worker_mod, "settings", test_settings):
                meta = worker_mod._apply_gpu_optimizations(pipeline, fake_torch)

            self.assertEqual(pipeline.inference_dtype, "bf16")
            self.assertEqual(pipeline.tryon_model.moved_to, (pipeline.device, "bf16"))
            self.assertTrue(meta["torch_compile_enabled"])
            self.assertEqual(meta["torch_compile_mode"], "reduce-overhead")
            self.assertEqual(compiled_calls, ["reduce-overhead"])

    def test_apply_gpu_optimizations_compile_fallback_on_error(self):
        with tempfile.TemporaryDirectory() as td:
            test_settings = _make_settings(Path(td), enable_torch_compile=True)

            def _boom(fn, mode=None):
                raise RuntimeError("inductor unavailable")

            fake_torch = types.SimpleNamespace(
                bfloat16="bf16",
                cuda=types.SimpleNamespace(
                    is_available=lambda: True,
                    is_bf16_supported=lambda: True,
                ),
                compile=_boom,
            )
            pipeline = SimpleNamespace(
                device=SimpleNamespace(type="cuda"),
                inference_dtype="bf16",
                tryon_model=SimpleNamespace(forward_for_cfg=lambda *a, **k: None),
            )

            with patch.object(worker_mod, "settings", test_settings):
                meta = worker_mod._apply_gpu_optimizations(pipeline, fake_torch)

            self.assertFalse(meta["torch_compile_enabled"])
            self.assertEqual(meta["inference_dtype"], "bf16")

    def test_save_output_image_jpeg_and_png(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            img = Image.new("RGB", (64, 64), color=(120, 45, 200))

            with patch.object(worker_mod, "settings", _make_settings(tmp_path, output_image_format="jpeg", output_image_quality=90)):
                jpg_path = worker_mod._save_output_image(img, tmp_path)
                self.assertEqual(jpg_path.suffix, ".jpg")
                self.assertTrue(jpg_path.exists() and jpg_path.stat().st_size > 0)

            with patch.object(worker_mod, "settings", _make_settings(tmp_path, output_image_format="png")):
                png_path = worker_mod._save_output_image(img, tmp_path)
                self.assertEqual(png_path.suffix, ".png")
                self.assertTrue(png_path.exists() and png_path.stat().st_size > 0)



    def test_person_prep_cache_ram_only_ttl_lru_and_hash_key(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            test_settings = _make_settings(
                tmp_path,
                person_prep_memory_cache_size=2,
                person_prep_cache_ttl_seconds=60,
            )
            with patch.object(worker_mod, "settings", test_settings):
                worker_mod._PERSON_PREP_MEMORY_CACHE.clear()

                person_a = tmp_path / "person-a.jpg"
                person_b = tmp_path / "person-b.jpg"
                person_a.write_bytes(b"same-person-bytes")
                person_b.write_bytes(b"same-person-bytes")
                sha = worker_mod._file_sha256(person_a)
                self.assertEqual(sha, worker_mod._file_sha256(person_b))
                self.assertNotEqual(sha, "a" * 64)

                k_hash_1 = worker_mod._build_person_prep_cache_key(
                    "https://proj.supabase.co/storage/v1/object/sign/tryon-models/a.jpg?token=sig1",
                    sha,
                    (576, 384),
                )
                k_hash_2 = worker_mod._build_person_prep_cache_key(
                    "https://proj.supabase.co/storage/v1/object/sign/tryon-models/b.jpg?token=sig2",
                    sha.upper(),
                    (576, 384),
                )
                self.assertEqual(k_hash_1, k_hash_2)

                other = tmp_path / "person-other.jpg"
                other.write_bytes(b"different-person-bytes")
                k_other = worker_mod._build_person_prep_cache_key(
                    "https://proj.supabase.co/storage/v1/object/sign/tryon-models/a.jpg?token=sig1",
                    worker_mod._file_sha256(other),
                    (576, 384),
                )
                self.assertNotEqual(k_hash_1, k_other)

                k_url_1 = worker_mod._build_person_prep_cache_key(
                    "https://proj.supabase.co/storage/v1/object/sign/tryon-models/p1.jpg?token=aaa",
                    None,
                    (576, 384),
                )
                k_url_2 = worker_mod._build_person_prep_cache_key(
                    "https://proj.supabase.co/storage/v1/object/sign/tryon-models/p1.jpg?token=bbb",
                    None,
                    (576, 384),
                )
                self.assertEqual(k_url_1, k_url_2)

                p_np = np.full((8, 8, 3), 5, dtype=np.uint8)
                p_pose = np.full((8, 8, 3), 6, dtype=np.uint8)
                p_seg = np.full((8, 8), 7, dtype=np.uint8)

                worker_mod._save_person_prep_cache(k_hash_1, p_np, p_pose, p_seg, now=100.0)
                hit = worker_mod._load_person_prep_cache(k_hash_1, now=130.0)
                self.assertIsNotNone(hit)
                self.assertTrue(np.array_equal(hit[0], p_np))

                # Expired after TTL
                self.assertIsNone(worker_mod._load_person_prep_cache(k_hash_1, now=161.0))

                # LRU eviction with max size 2
                worker_mod._save_person_prep_cache("k1", p_np, p_pose, p_seg, now=200.0)
                worker_mod._save_person_prep_cache("k2", p_np, p_pose, p_seg, now=200.0)
                worker_mod._save_person_prep_cache("k3", p_np, p_pose, p_seg, now=200.0)
                self.assertNotIn("k1", worker_mod._PERSON_PREP_MEMORY_CACHE)
                self.assertIn("k2", worker_mod._PERSON_PREP_MEMORY_CACHE)
                self.assertIn("k3", worker_mod._PERSON_PREP_MEMORY_CACHE)

                # Confirm nothing was written to disk for person prep cache
                self.assertEqual(list(test_settings.garment_prep_cache_dir.glob("*")), [])



    def test_default_torch_compile_is_disabled(self):
        with patch.dict("os.environ", {}, clear=True):
            loaded = worker_mod.settings.__class__.__module__
            import importlib
            cfg_mod = importlib.import_module(loaded)
            s = cfg_mod.load_settings()
            self.assertFalse(s.enable_torch_compile)
            self.assertEqual(s.worker_concurrency, 1)



    def test_prepare_model_input_tensor_handles_2d_pose_and_3d_rgb(self):
        class FakeTensor:
            def __init__(self, arr: np.ndarray):
                self.arr = arr
                self.device = None
                self.dtype = None

            def repeat(self, *dims):
                arr = self.arr
                while arr.ndim < len(dims):
                    arr = np.expand_dims(arr, axis=0)
                return FakeTensor(np.tile(arr, dims))

            def to(self, *, device=None, dtype=None):
                self.device = device
                self.dtype = dtype
                return self

        def fake_numpy_to_torch(img: np.ndarray) -> FakeTensor:
            if img.ndim == 3:
                return FakeTensor(np.transpose(img, (2, 0, 1)))
            return FakeTensor(img)

        pose_2d = np.zeros((16, 12), dtype=np.uint8)
        rgb_3d = np.zeros((16, 12, 3), dtype=np.uint8)

        pose_t = worker_mod._prepare_model_input_tensor(
            pose_2d,
            numpy_to_torch_fn=fake_numpy_to_torch,
            normalize_fn=lambda t: t,
            device="cuda",
            dtype="bfloat16",
        )
        rgb_t = worker_mod._prepare_model_input_tensor(
            rgb_3d,
            numpy_to_torch_fn=fake_numpy_to_torch,
            normalize_fn=lambda t: t,
            device="cuda",
            dtype="bfloat16",
        )

        self.assertEqual(pose_t.arr.shape, (1, 1, 16, 12))
        self.assertEqual(rgb_t.arr.shape, (1, 3, 16, 12))
        self.assertEqual(pose_t.device, "cuda")
        self.assertEqual(pose_t.dtype, "bfloat16")


if __name__ == "__main__":
    unittest.main()
