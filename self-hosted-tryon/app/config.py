import os
from dataclasses import dataclass
from pathlib import Path


def _parse_bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


@dataclass(frozen=True)
class Settings:
    auth_token: str
    num_timesteps: int
    worker_concurrency: int
    redis_url: str
    queue_name: str
    host: str
    port: int
    public_base_url: str
    output_storage_backend: str
    outputs_dir: Path
    weights_dir: Path
    download_cache_dir: Path
    garment_prep_cache_dir: Path
    garment_prep_memory_cache_size: int
    enable_garment_prep_cache: bool
    enable_person_prep_cache: bool
    person_prep_cache_ttl_seconds: int
    person_prep_memory_cache_size: int
    enable_torch_compile: bool
    torch_compile_mode: str
    enable_pipeline_warmup: bool
    prefer_bfloat16: bool
    output_image_format: str
    output_image_quality: int
    job_timeout: int
    result_ttl: int
    download_cache_ttl_seconds: int
    supabase_url: str
    supabase_service_role_key: str
    supabase_output_bucket: str
    supabase_output_prefix: str
    s3_bucket_name: str
    s3_region: str
    s3_access_key_id: str
    s3_secret_access_key: str
    s3_endpoint_url: str
    s3_public_base_url: str
    s3_output_prefix: str


def load_settings() -> Settings:
    outputs_dir = Path(os.getenv("OUTPUTS_DIR", "./outputs")).resolve()
    weights_dir = Path(os.getenv("WEIGHTS_DIR", "./weights")).resolve()
    download_cache_dir = Path(os.getenv("DOWNLOAD_CACHE_DIR", "./cache/downloads")).resolve()
    garment_prep_cache_dir = Path(os.getenv("GARMENT_PREP_CACHE_DIR", "./cache/garment_prep")).resolve()
    outputs_dir.mkdir(parents=True, exist_ok=True)
    weights_dir.mkdir(parents=True, exist_ok=True)
    download_cache_dir.mkdir(parents=True, exist_ok=True)
    garment_prep_cache_dir.mkdir(parents=True, exist_ok=True)

    num_timesteps = int(os.getenv("NUM_TIMESTEPS", "18"))
    if num_timesteps < 8:
        num_timesteps = 8
    elif num_timesteps > 50:
        num_timesteps = 50

    garment_prep_memory_cache_size = max(int(os.getenv("GARMENT_PREP_MEMORY_CACHE_SIZE", "64")), 0)
    person_prep_memory_cache_size = max(int(os.getenv("PERSON_PREP_MEMORY_CACHE_SIZE", "64")), 0)
    person_prep_cache_ttl_seconds = max(int(os.getenv("PERSON_PREP_CACHE_TTL_SECONDS", "1800")), 0)

    output_image_format = os.getenv("OUTPUT_IMAGE_FORMAT", "jpeg").strip().lower()
    if output_image_format not in {"jpeg", "jpg", "png", "webp"}:
        output_image_format = "jpeg"
    if output_image_format == "jpg":
        output_image_format = "jpeg"

    output_image_quality = int(os.getenv("OUTPUT_IMAGE_QUALITY", "92"))
    output_image_quality = max(60, min(output_image_quality, 98))

    torch_compile_mode = os.getenv("TORCH_COMPILE_MODE", "reduce-overhead").strip() or "reduce-overhead"

    return Settings(
        auth_token=os.getenv("FASHN_TRYON_AUTH_TOKEN", ""),
        num_timesteps=num_timesteps,
        worker_concurrency=max(1, min(4, int(os.getenv("WORKER_CONCURRENCY", "1")))),
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        queue_name=os.getenv("RQ_QUEUE_NAME", "tryon"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        public_base_url=os.getenv("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/"),
        output_storage_backend=os.getenv("OUTPUT_STORAGE_BACKEND", "local").strip().lower(),
        outputs_dir=outputs_dir,
        weights_dir=weights_dir,
        download_cache_dir=download_cache_dir,
        garment_prep_cache_dir=garment_prep_cache_dir,
        garment_prep_memory_cache_size=garment_prep_memory_cache_size,
        enable_garment_prep_cache=_parse_bool_env("ENABLE_GARMENT_PREP_CACHE", True),
        enable_person_prep_cache=_parse_bool_env("ENABLE_PERSON_PREP_CACHE", True),
        person_prep_cache_ttl_seconds=person_prep_cache_ttl_seconds,
        person_prep_memory_cache_size=person_prep_memory_cache_size,
        enable_torch_compile=_parse_bool_env("ENABLE_TORCH_COMPILE", False),
        torch_compile_mode=torch_compile_mode,
        enable_pipeline_warmup=_parse_bool_env("ENABLE_PIPELINE_WARMUP", True),
        prefer_bfloat16=_parse_bool_env("PREFER_BFLOAT16", True),
        output_image_format=output_image_format,
        output_image_quality=output_image_quality,
        job_timeout=int(os.getenv("RQ_JOB_TIMEOUT", "900")),
        result_ttl=int(os.getenv("RQ_RESULT_TTL", "86400")),
        download_cache_ttl_seconds=int(os.getenv("DOWNLOAD_CACHE_TTL_SECONDS", "604800")),
        supabase_url=os.getenv("SUPABASE_URL", "").rstrip("/"),
        supabase_service_role_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
        supabase_output_bucket=os.getenv("SUPABASE_OUTPUT_BUCKET", "tryon-images"),
        supabase_output_prefix=os.getenv("SUPABASE_OUTPUT_PREFIX", "self-hosted-results").strip("/"),
        s3_bucket_name=os.getenv("S3_BUCKET_NAME", ""),
        s3_region=os.getenv("S3_REGION", ""),
        s3_access_key_id=os.getenv("S3_ACCESS_KEY_ID", ""),
        s3_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY", ""),
        s3_endpoint_url=os.getenv("S3_ENDPOINT_URL", "").rstrip("/"),
        s3_public_base_url=os.getenv("S3_PUBLIC_BASE_URL", "").rstrip("/"),
        s3_output_prefix=os.getenv("S3_OUTPUT_PREFIX", "self-hosted-results").strip("/"),
    )


settings = load_settings()
