"""HTTP Request / Response"""
import json
import urllib.parse
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Request:
    method: str
    path: str
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    query_params: dict[str, str] = field(default_factory=dict)
    path_params: dict[str, str] = field(default_factory=dict)

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8")) if self.body else {}

    def text(self) -> str:
        return self.body.decode("utf-8")

    def get_header(self, name: str) -> str | None:
        return self.headers.get(name.lower())

    @staticmethod
    def parse_query_string(query_string: str) -> dict[str, str]:
        params = {}
        if not query_string:
            return params
        for pair in query_string.split("&"):
            if "=" in pair:
                key, value = pair.split("=", 1)
                params[urllib.parse.unquote(key)] = urllib.parse.unquote(value)
        return params


@dataclass
class Response:
    status: int = 200
    body: bytes | str = b""
    headers: dict[str, str] = field(default_factory=dict)

    @classmethod
    def json(cls, data: Any, status: int = 200) -> "Response":
        body = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
        return cls(status=status, body=body, headers={
            "Content-Type": "application/json; charset=utf-8",
            "Content-Length": str(len(body)),
        })

    @classmethod
    def text(cls, text: str, status: int = 200) -> "Response":
        body = text.encode("utf-8")
        return cls(status=status, body=body, headers={
            "Content-Type": "text/plain; charset=utf-8",
            "Content-Length": str(len(body)),
        })

    @classmethod
    def error(cls, message: str, status: int = 500) -> "Response":
        return cls.json({"error": message}, status)

    @classmethod
    def not_found(cls, message: str = "Not Found") -> "Response":
        return cls.error(message, 404)

    @classmethod
    def bad_request(cls, message: str = "Bad Request") -> "Response":
        return cls.error(message, 400)

    def to_bytes(self) -> bytes:
        if isinstance(self.body, str):
            body = self.body.encode("utf-8")
        else:
            body = self.body
        status_text = {200: "OK", 201: "Created", 204: "No Content",
                       400: "Bad Request", 401: "Unauthorized", 403: "Forbidden",
                       404: "Not Found", 500: "Internal Server Error"}.get(self.status, "Unknown")
        lines = [f"HTTP/1.1 {self.status} {status_text}"]
        for key, value in self.headers.items():
            lines.append(f"{key}: {value}")
        lines.append("")
        return "\r\n".join(lines).encode("utf-8") + b"\r\n" + body
