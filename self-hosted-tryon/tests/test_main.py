import sys
import types
import unittest
from unittest.mock import MagicMock, patch


def _install_stub_modules():
    """Install lightweight stubs for fastapi, redis, rq, pydantic, and worker when absent."""
    if "fastapi" not in sys.modules:
        fastapi = types.ModuleType("fastapi")

        class HTTPException(Exception):
            def __init__(self, status_code: int, detail: str = ""):
                super().__init__(detail)
                self.status_code = status_code
                self.detail = detail

        class FastAPI:
            def __init__(self, **kwargs):
                pass

            def mount(self, *args, **kwargs):
                pass

            def get(self, *args, **kwargs):
                return lambda fn: fn

            def post(self, *args, **kwargs):
                return lambda fn: fn

        fastapi.Depends = lambda fn: fn
        fastapi.FastAPI = FastAPI
        fastapi.Header = lambda default=None: default
        fastapi.HTTPException = HTTPException
        sys.modules["fastapi"] = fastapi

        responses = types.ModuleType("fastapi.responses")

        class FileResponse:
            def __init__(self, path):
                self.path = path

        responses.FileResponse = FileResponse
        sys.modules["fastapi.responses"] = responses

    if "redis" not in sys.modules:
        redis_mod = types.ModuleType("redis")
        redis_mod.Redis = MagicMock()
        sys.modules["redis"] = redis_mod

    if "rq" not in sys.modules:
        rq_mod = types.ModuleType("rq")
        rq_mod.Queue = MagicMock()
        rq_mod.Worker = MagicMock()
        rq_mod.get_current_job = lambda: None
        sys.modules["rq"] = rq_mod

        rq_job = types.ModuleType("rq.job")
        rq_job.Job = MagicMock()
        sys.modules["rq.job"] = rq_job

    if "pydantic" not in sys.modules:
        pydantic_mod = types.ModuleType("pydantic")

        class BaseModel:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)

        pydantic_mod.BaseModel = BaseModel
        pydantic_mod.Field = lambda default=None, **kwargs: default
        pydantic_mod.HttpUrl = str
        sys.modules["pydantic"] = pydantic_mod


_install_stub_modules()

# Stub heavy GPU worker module only during app.main import so test_worker can import the real module
_had_worker = "app.worker" in sys.modules
if not _had_worker:
    _worker_stub = types.ModuleType("app.worker")
    _worker_stub.run_tryon_job = MagicMock()
    sys.modules["app.worker"] = _worker_stub

from fastapi import HTTPException  # noqa: E402
from app import main as app_main  # noqa: E402

if not _had_worker:
    sys.modules.pop("app.worker", None)


class _FakeWorker:
    def __init__(self, state: str):
        self._state = state

    def get_state(self) -> str:
        return self._state


class _FakePayload:
    person_image_url = "https://cdn.shopify.com/person.jpg"
    garment_image_url = "https://cdn.shopify.com/garment.jpg"
    category = "tops"
    session_id = "sess_1"
    public_id = "pub_1"
    model_image_hash = "abc123"
    num_timesteps = None


class SubmitJobWorkerReadinessTests(unittest.TestCase):
    def test_submit_job_returns_503_when_no_active_worker(self):
        queue = MagicMock()
        with patch.object(app_main.Worker, "all", return_value=[]):
            with self.assertRaises(HTTPException) as ctx:
                app_main.submit_job(_FakePayload(), queue=queue)

        self.assertEqual(ctx.exception.status_code, 503)
        queue.enqueue.assert_not_called()

    def test_submit_job_returns_503_when_only_suspended_workers_exist(self):
        queue = MagicMock()
        with patch.object(app_main.Worker, "all", return_value=[_FakeWorker("suspended")]):
            with self.assertRaises(HTTPException) as ctx:
                app_main.submit_job(_FakePayload(), queue=queue)

        self.assertEqual(ctx.exception.status_code, 503)
        queue.enqueue.assert_not_called()

    def test_submit_job_returns_503_when_redis_check_fails(self):
        queue = MagicMock()
        with patch.object(app_main.Worker, "all", side_effect=RuntimeError("redis down")):
            with self.assertRaises(HTTPException) as ctx:
                app_main.submit_job(_FakePayload(), queue=queue)

        self.assertEqual(ctx.exception.status_code, 503)
        queue.enqueue.assert_not_called()

    def test_submit_job_rejects_disallowed_image_url(self):
        queue = MagicMock()
        payload = _FakePayload()
        payload.person_image_url = "https://evil.example/person.jpg"
        with patch.object(app_main.Worker, "all", return_value=[_FakeWorker("idle")]):
            with self.assertRaises(HTTPException) as ctx:
                app_main.submit_job(payload, queue=queue)
        self.assertEqual(ctx.exception.status_code, 400)
        queue.enqueue.assert_not_called()

    def test_submit_job_enqueues_when_active_worker_is_listening(self):
        fake_job = MagicMock()
        fake_job.id = "job-123"
        fake_job.meta = {}
        queue = MagicMock()
        queue.enqueue.return_value = fake_job

        with patch.object(app_main.Worker, "all", return_value=[_FakeWorker("idle")]):
            res = app_main.submit_job(_FakePayload(), queue=queue)

        self.assertEqual(res.job_id, "job-123")
        self.assertEqual(res.status, "queued")
        queue.enqueue.assert_called_once()
        fake_job.save_meta.assert_called_once()

    def test_healthcheck_reports_active_workers_and_worker_ready(self):
        with patch.object(app_main, "get_queue", return_value=MagicMock()), patch.object(
            app_main.Worker, "all", return_value=[_FakeWorker("busy")]
        ):
            res = app_main.healthcheck()

        self.assertTrue(res["ok"])
        self.assertTrue(res["worker_ready"])
        self.assertNotIn("outputs_dir", res)
        self.assertNotIn("weights_dir", res)


class AuthAndOutputTests(unittest.TestCase):
    def test_require_auth_rejects_missing_token_configuration(self):
        fake_settings = MagicMock()
        fake_settings.auth_token = ""
        with patch.object(app_main, "settings", fake_settings):
            with self.assertRaises(HTTPException) as ctx:
                app_main.require_auth(authorization=None)
        self.assertEqual(ctx.exception.status_code, 503)

    def test_require_auth_rejects_wrong_bearer_token(self):
        fake_settings = MagicMock()
        fake_settings.auth_token = "expected-token"
        with patch.object(app_main, "settings", fake_settings):
            with self.assertRaises(HTTPException) as ctx:
                app_main.require_auth(authorization="Bearer other-token")
        self.assertEqual(ctx.exception.status_code, 401)

    def test_require_auth_accepts_matching_bearer_token(self):
        fake_settings = MagicMock()
        fake_settings.auth_token = "expected-token"
        with patch.object(app_main, "settings", fake_settings):
            app_main.require_auth(authorization="Bearer expected-token")

    def test_safe_output_path_rejects_parent_segments(self):
        with self.assertRaises(HTTPException) as ctx:
            app_main._safe_output_path("../secret.txt")
        self.assertEqual(ctx.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
