"""HTTP 中间件"""
import asyncio
import time
from typing import Awaitable, Callable

from core.request import Request, Response
from infrastructure.logging import get_logger

_logger = get_logger(__name__)

Middleware = Callable[[Request, Callable], Awaitable[Response]]


def cors_middleware(allow_origins: list[str] = None) -> Middleware:
    origins = allow_origins or ["http://localhost:5173", "http://localhost:3000"]
    async def middleware(request: Request, next_handler: Callable) -> Response:
        if request.method == "OPTIONS":
            return Response(status=204, headers={
                "Access-Control-Allow-Origin": ", ".join(origins),
                "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, Authorization",
                "Access-Control-Allow-Credentials": "true",
            })
        response = await next_handler(request)
        if isinstance(response, Response):
            origin = request.get_header("origin") or "*"
            if origin in origins or "*" in origins:
                response.headers["Access-Control-Allow-Origin"] = origin
                response.headers["Access-Control-Allow-Credentials"] = "true"
        return response
    return middleware


def logging_middleware() -> Middleware:
    async def middleware(request: Request, next_handler: Callable) -> Response:
        start = time.time()
        response = await next_handler(request)
        elapsed = (time.time() - start) * 1000
        _logger.info("[%s] %s -> %s (%.1fms)", request.method, request.path, response.status, elapsed)
        return response
    return middleware


def error_middleware() -> Middleware:
    async def middleware(request: Request, next_handler: Callable) -> Response:
        try:
            return await next_handler(request)
        except Exception as e:
            _logger.error("Unhandled error: %s", e, exc_info=True)
            import traceback
            traceback.print_exc()
            return Response.error("Internal Server Error", 500)
    return middleware


def compose_middleware(*middlewares: Middleware) -> Middleware:
    async def composed(request: Request, final_handler: Callable) -> Response:
        handler = final_handler
        for mw in reversed(middlewares):
            handler = lambda req, h=handler, m=mw: m(req, h)
        return await handler(request)
    return composed
