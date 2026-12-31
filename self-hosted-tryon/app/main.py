import hmac
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from redis import Redis
from rq import Queue, Worker
from rq.job import Job

from .config import settings
from .image_url_allowlist import is_allowed_tryon_image_url
from .schemas import JobStatusResponse, SubmitJobRequest, SubmitJobResponse
from .worker import run_tryon_job

app = FastAPI(title="Omafit Self-Hosted Try-On", version="1.1.0")


def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url)


def get_queue() -> Queue:
    return Queue(settings.queue_name, connection=get_redis(), default_timeout=settings.job_timeout)


def count_active_workers(queue: Queue) -> int:
    workers = Worker.all(queue=queue)
    active = 0
    for worker in workers:
        state = worker.get_state()
        if state != "suspended":
            active += 1
    return active


def require_auth(authorization: Optional[str] = Header(default=None)) -> None:
    if not settings.auth_token:
        raise HTTPException(status_code=503, detail="Auth token is not configured")
    expected = f"Bearer {settings.auth_token}"
    provided = authorization or ""
    if len(provided) != len(expected) or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health")
def healthcheck() -> dict:
    active_workers: Optional[int] = None
    try:
        active_workers = count_active_workers(get_queue())
    except Exception:
        active_workers = None

    return {
        "ok": True,
        "worker_ready": bool(active_workers and active_workers > 0),
    }


def _safe_output_path(file_name: str) -> Path:
    cleaned = Path(file_name).name
    if not cleaned or cleaned != file_name or cleaned in {".", ".."}:
        raise HTTPException(status_code=404, detail="Not found")
    outputs_dir = settings.outputs_dir.resolve()
    path = (outputs_dir / cleaned).resolve()
    if path.parent != outputs_dir or not path.is_file():
        raise HTTPException(status_code=404, detail="Not found")
    return path


@app.get("/outputs/{file_name}", dependencies=[Depends(require_auth)])
def get_output(file_name: str) -> FileResponse:
    return FileResponse(_safe_output_path(file_name))


@app.post("/jobs", response_model=SubmitJobResponse, dependencies=[Depends(require_auth)])
def submit_job(payload: SubmitJobRequest, queue: Queue = Depends(get_queue)) -> SubmitJobResponse:
    if not is_allowed_tryon_image_url(str(payload.person_image_url)) or not is_allowed_tryon_image_url(
        str(payload.garment_image_url)
    ):
        raise HTTPException(status_code=400, detail="Image URL is not allowed")

    try:
        active_workers = count_active_workers(queue)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to verify active try-on workers; queue unavailable",
        ) from exc

    if active_workers < 1:
        raise HTTPException(
            status_code=503,
            detail=f"No active worker listening on queue '{settings.queue_name}'; warming up or unavailable",
        )

    job = queue.enqueue(
        run_tryon_job,
        person_image_url=str(payload.person_image_url),
        garment_image_url=str(payload.garment_image_url),
        category=payload.category,
        session_id=payload.session_id,
        public_id=payload.public_id,
        model_image_hash=payload.model_image_hash,
        num_timesteps=payload.num_timesteps,
        result_ttl=settings.result_ttl,
    )
    job.meta.update(
        {
            "status": "queued",
            "session_id": payload.session_id,
            "public_id": payload.public_id,
        }
    )
    job.save_meta()
    return SubmitJobResponse(job_id=job.id, status="queued")


@app.get("/jobs/{job_id}", response_model=JobStatusResponse, dependencies=[Depends(require_auth)])
def get_job_status(job_id: str, redis: Redis = Depends(get_redis)) -> JobStatusResponse:
    try:
        job = Job.fetch(job_id, connection=redis)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}") from exc

    if job.is_finished:
        result = job.result or {}
        return JobStatusResponse(
            job_id=job.id,
            status="completed",
            stage="completed",
            result_url=result.get("result_url"),
            timings=result.get("timings"),
        )

    if job.is_failed:
        error = job.meta.get("error") or (job.exc_info.splitlines()[-1] if job.exc_info else "Job failed")
        return JobStatusResponse(
            job_id=job.id,
            status="failed",
            stage=job.meta.get("stage"),
            error=error,
            timings=job.meta.get("timings"),
        )

    meta_status = job.meta.get("status") or ("processing" if job.is_started else "queued")
    return JobStatusResponse(
        job_id=job.id,
        status=meta_status,
        stage=job.meta.get("stage"),
        timings=job.meta.get("timings"),
    )
