"""Request body size limit for a single route."""

from fastapi import status
from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class BodySizeLimitMiddleware:
    """Reject a request as soon as its body is known to be over the limit."""

    def __init__(self, app: ASGIApp, *, method: str, path: str, max_bytes: int, message: str) -> None:
        self.app: ASGIApp = app
        self.method: str = method
        self.path: str = path
        self.max_bytes: int = max_bytes
        self.message: str = message

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Pass the request on, counting its body bytes against the limit."""
        if scope['type'] != 'http' or scope['method'] != self.method or scope['path'] != self.path:
            await self.app(scope, receive, send)
            return

        declared = Headers(scope=scope).get('content-length', '')
        declared_too_large = declared.isdigit() and int(declared) > self.max_bytes
        received = 0

        async def receive_with_limit() -> Message:
            nonlocal received
            if declared_too_large:
                # Fail before reading anything: the client already told us the size
                raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=self.message)

            # Count the bytes too: a chunked upload declares no size
            message = await receive()
            if message['type'] == 'http.request':
                received += len(message.get('body', b''))
                if received > self.max_bytes:
                    raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=self.message)
            return message

        await self.app(scope, receive_with_limit, send)
