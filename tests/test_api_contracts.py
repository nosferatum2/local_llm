import asyncio
import unittest
from types import SimpleNamespace

from fastapi import HTTPException
from starlette.requests import Request

from gateway.api.v1.endpoints.chat import chat_completions
from gateway.main import app as gateway_app
from shared.schemas import GenerateRequest
from worker.api.v1.endpoints.generate import generate as worker_generate
from worker.api.v1.endpoints.health import health as worker_health
from worker.core.config import settings
from worker.main import app as worker_app


class FakeWorkerClient:
    async def generate(self, request):
        return {
            "id": "chatcmpl-gateway",
            "object": "chat.completion",
            "created": 1,
            "model": request.model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "ok"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }

    async def generate_stream(self, request):
        yield b"data: gateway-chunk\n\n"
        yield b"data: [DONE]\n\n"


class FakeLLMEngine:
    async def generate(self, messages, max_tokens, temperature, top_p):
        return {
            "choices": [
                {
                    "message": {"content": "worker-ok"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 5},
        }

    async def generate_stream(self, messages, max_tokens, temperature, top_p):
        yield {
            "choices": [
                {
                    "delta": {"content": "worker-stream"},
                    "finish_reason": None,
                }
            ]
        }


class ApiContractTests(unittest.TestCase):
    @staticmethod
    async def _collect_stream(response) -> str:
        chunks = []
        async for chunk in response.body_iterator:
            chunks.append(chunk.decode() if isinstance(chunk, bytes) else chunk)
        return "".join(chunks)

    def test_main_apps_expose_expected_microservice_routes(self):
        gateway_paths = {route.path for route in gateway_app.routes if hasattr(route, "path")}
        worker_paths = {route.path for route in worker_app.routes if hasattr(route, "path")}

        self.assertIn("/v1/chat/completions", gateway_paths)
        self.assertIn("/v1/health", gateway_paths)
        self.assertIn("/v1/generate", worker_paths)
        self.assertIn("/v1/health", worker_paths)

    def test_worker_health_reports_degraded_when_engine_missing(self):
        request = Request(
            {
                "type": "http",
                "app": SimpleNamespace(state=SimpleNamespace(startup_error=None)),
                "method": "GET",
                "path": "/health",
                "headers": [],
            }
        )

        response = asyncio.run(worker_health(request, None))

        self.assertEqual(response.status, "degraded")
        self.assertFalse(response.model_loaded)

    def test_worker_generate_rejects_requests_above_worker_limit(self):
        request = GenerateRequest(
            messages=[{"role": "user", "content": "hello"}],
            max_tokens=settings.MAX_TOKENS + 1,
        )

        with self.assertRaises(HTTPException) as context:
            asyncio.run(worker_generate(request, FakeLLMEngine()))

        self.assertEqual(context.exception.status_code, 422)
        self.assertIn(str(settings.MAX_TOKENS), context.exception.detail)

    def test_worker_generate_stream_returns_sse_payload(self):
        request = GenerateRequest(messages=[{"role": "user", "content": "hello"}], stream=True)
        response = asyncio.run(worker_generate(request, FakeLLMEngine()))
        body = asyncio.run(self._collect_stream(response))

        self.assertIn("data: ", body)
        self.assertIn("worker-stream", body)
        self.assertIn("[DONE]", body)

    def test_gateway_chat_stream_proxies_worker_stream(self):
        request = GenerateRequest(messages=[{"role": "user", "content": "hello"}], stream=True)
        response = asyncio.run(chat_completions(request, FakeWorkerClient()))
        body = asyncio.run(self._collect_stream(response))

        self.assertIn("gateway-chunk", body)
        self.assertIn("[DONE]", body)


if __name__ == "__main__":
    unittest.main()
