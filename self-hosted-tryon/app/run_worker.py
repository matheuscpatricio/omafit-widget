import logging
import multiprocessing
import signal
import sys
import time

from redis import Redis
from rq import Queue, SimpleWorker

from .config import settings
from .worker import _load_pipeline, warmup_pipeline


_LOGGER = logging.getLogger("omafit.tryon.bootstrap")


def _run_single_worker(worker_index: int = 1) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format=f"%(asctime)s [worker-{worker_index}] %(levelname)s %(name)s: %(message)s",
    )
    redis = Redis.from_url(settings.redis_url)
    queue = Queue(
        settings.queue_name,
        connection=redis,
        default_timeout=settings.job_timeout,
    )

    try:
        _, load_seconds, cache_hit = _load_pipeline()
        _LOGGER.info(
            "Pipeline preloaded before starting worker-%s (seconds=%.3f, cache_hit=%s)",
            worker_index,
            load_seconds,
            cache_hit,
        )
        warmup_seconds = warmup_pipeline()
        if warmup_seconds > 0:
            _LOGGER.info(
                "Pipeline warmup completed before worker-%s loop (seconds=%.3f)",
                worker_index,
                warmup_seconds,
            )
    except Exception:
        _LOGGER.exception("Pipeline preload failed on worker-%s; will retry lazily on first job", worker_index)

    worker = SimpleWorker([queue], connection=redis)
    _LOGGER.info("Starting SimpleWorker-%s for queue=%s", worker_index, settings.queue_name)
    worker.work()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    concurrency = max(1, int(settings.worker_concurrency))
    if concurrency == 1:
        _run_single_worker(1)
        return

    _LOGGER.info("Launching %s GPU try-on workers via spawn for queue=%s", concurrency, settings.queue_name)
    ctx = multiprocessing.get_context("spawn")
    procs = [ctx.Process(target=_run_single_worker, args=(idx,), daemon=False) for idx in range(1, concurrency + 1)]

    def _shutdown(signum, _frame):
        _LOGGER.info("Received signal %s; terminating %s worker processes", signum, len(procs))
        for p in procs:
            if p.is_alive():
                p.terminate()
        for p in procs:
            p.join(timeout=15)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    for p in procs:
        p.start()

    try:
        while True:
            for p in procs:
                if not p.is_alive():
                    exit_code = p.exitcode
                    _LOGGER.error("Worker process %s exited unexpectedly with code %s; stopping supervisor", p.pid, exit_code)
                    for other in procs:
                        if other.is_alive():
                            other.terminate()
                    for other in procs:
                        other.join(timeout=15)
                    sys.exit(exit_code or 1)
            time.sleep(2)
    except KeyboardInterrupt:
        _shutdown(signal.SIGINT, None)


if __name__ == "__main__":
    main()
