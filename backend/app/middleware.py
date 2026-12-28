import logging
import traceback

from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)

# Above the largest recording, which has its own limit.
MAX_BODY_BYTES = 3_000_000
HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}


class SecurityMiddleware:
    """Protects every answer, limits every request, and keeps user text out of the error log."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self._app(scope, receive, send)
        started = False

        async def send_protected(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                MutableHeaders(scope=message).update(HEADERS)
            await send(message)

        try:
            await self._app(scope, limit_body(receive), send_protected)
        except Exception as error:
            # The message is left out, because it can contain the user's words.
            trace = "".join(traceback.format_tb(error.__traceback__))
            logger.error("Unexpected %s\n%s", type(error).__name__, trace)
            if not started:
                response = JSONResponse(
                    {"error": "Something went wrong. Please try again."}, status_code=500
                )
                await response(scope, receive, send_protected)


def limit_body(receive: Receive) -> Receive:
    """Count while reading, because a request can lie about its size."""
    size = 0

    async def receive_limited() -> Message:
        nonlocal size
        message = await receive()
        size += len(message.get("body", b""))
        if size > MAX_BODY_BYTES:
            # FastAPI turns any other exception into a 400.
            raise HTTPException(413, "That request is too large.")
        return message

    return receive_limited
