"""手动 HTTP 服务器"""
import asyncio
import urllib.parse
from typing import Callable

from core.middleware import Middleware
from core.request import Request, Response
from core.router import Router
from infrastructure.logging import get_logger

_logger = get_logger(__name__)


class HTTPServer:
    def __init__(self, host: str = "0.0.0.0", port: int = 8000):
        self.host = host
        self.port = port
        self.router = Router()
        self._middleware: Middleware | None = None
        self._server = None

    def add_route(self, method: str, path: str, handler: Callable) -> None:
        self.router.add(method, path, handler)

    def get(self, path: str, handler: Callable) -> None:
        self.add_route("GET", path, handler)

    def post(self, path: str, handler: Callable) -> None:
        self.add_route("POST", path, handler)

    def put(self, path: str, handler: Callable) -> None:
        self.add_route("PUT", path, handler)

    def delete(self, path: str, handler: Callable) -> None:
        self.add_route("DELETE", path, handler)

    def use(self, middleware: Middleware) -> None:
        if self._middleware is None:
            self._middleware = middleware
        else:
            old = self._middleware
            self._middleware = lambda req, nxt: old(req, lambda r: middleware(r, nxt))

    def use_multiple(self, *middlewares: Middleware) -> None:
        from core.middleware import compose_middleware
        self.use(compose_middleware(*middlewares))

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._handle_connection, self.host, self.port)
        _logger.info("Server started at http://%s:%s", self.host, self.port)
        async with self._server:
            await self._server.serve_forever()

    async def stop(self) -> None:
        if self._server:
            self._server.close()
            await self._server.wait_closed()

    async def _handle_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            request = await self._parse_request(reader)
            if request is None:
                writer.close()
                await writer.wait_closed()
                return

            matched = self.router.match(request.method, request.path)
            if matched:
                handler, path_params = matched
                request.path_params = path_params
                async def final_handler(req: Request) -> Response:
                    if asyncio.iscoroutinefunction(handler):
                        return await handler(req)
                    return handler(req)
                if self._middleware:
                    response = await self._middleware(request, final_handler)
                else:
                    response = await final_handler(request)
            else:
                response = Response.not_found()

            writer.write(response.to_bytes())
            await writer.drain()
        except Exception as e:
            _logger.warning("Connection error: %s", e)
        finally:
            writer.close()
            await writer.wait_closed()

    async def _parse_request(self, reader: asyncio.StreamReader) -> Request | None:
        try:
            request_line = await reader.readline()
            if not request_line:
                return None
            request_line = request_line.decode("utf-8").strip()
            parts = request_line.split(" ")
            if len(parts) != 3:
                return None
            method, raw_path, _ = parts
            parsed = urllib.parse.urlparse(raw_path)
            path = urllib.parse.unquote(parsed.path)
            query_params = Request.parse_query_string(parsed.query)

            headers = {}
            content_length = 0
            while True:
                line = await reader.readline()
                if line == b"\r\n":
                    break
                line = line.decode("utf-8").strip()
                if ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
                    if key.strip().lower() == "content-length":
                        content_length = int(value.strip())

            body = b""
            if content_length > 0:
                body = await reader.read(content_length)

            return Request(method=method, path=path, headers=headers, body=body, query_params=query_params)
        except Exception as e:
            _logger.warning("Parse request error: %s", e)
            return None
