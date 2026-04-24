import json
import logging

from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)


class JSONSanitizeMiddleware:
    """Sanitize JSON request bodies that contain unescaped control characters.

    Re-parses the body with ``json.loads(..., strict=False)`` and re-serializes
    it so FastAPI/Pydantic downstream receives strictly valid JSON.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        content_type = headers.get("content-type", "")

        if not content_type.startswith("application/json"):
            await self.app(scope, receive, send)
            return

        body = b""

        async def wrapped_receive() -> Message:
            nonlocal body
            message = await receive()
            if message.get("type") == "http.request":
                chunk = message.get("body", b"")
                body += chunk if isinstance(chunk, bytes) else chunk.encode()
                if message.get("more_body", False):
                    # Still receiving; return the chunk normally
                    return message
                # Full body received - sanitize
                try:
                    parsed = json.loads(body, strict=False)
                except json.JSONDecodeError:
                    # Not fixable here; pass through and let FastAPI reject it
                    pass
                else:
                    body = json.dumps(parsed, ensure_ascii=False).encode("utf-8")
                    # Update Content-Length so downstream sees the new size
                    new_headers = []
                    for k, v in scope["headers"]:
                        if k.decode().lower() == "content-length":
                            new_headers.append((k, str(len(body)).encode()))
                        else:
                            new_headers.append((k, v))
                    scope["headers"] = new_headers

                # Return the (possibly sanitized) body as a single message
                return {
                    "type": "http.request",
                    "body": body,
                    "more_body": False,
                }
            return message

        await self.app(scope, wrapped_receive, send)
