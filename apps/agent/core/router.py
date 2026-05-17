"""HTTP Router"""
import re
from typing import Callable

from core.request import Request, Response


class Router:
    def __init__(self):
        self._routes: dict[tuple[str, str], tuple[re.Pattern, list[str], Callable]] = {}
        self._prefix: str = ""

    def set_prefix(self, prefix: str) -> None:
        self._prefix = prefix

    def add(self, method: str, path: str, handler: Callable) -> None:
        full_path = self._prefix + path
        pattern, param_names = self._compile_path(full_path)
        self._routes[(method.upper(), full_path)] = (pattern, param_names, handler)

    def get(self, path: str, handler: Callable) -> None:
        self.add("GET", path, handler)

    def post(self, path: str, handler: Callable) -> None:
        self.add("POST", path, handler)

    def put(self, path: str, handler: Callable) -> None:
        self.add("PUT", path, handler)

    def delete(self, path: str, handler: Callable) -> None:
        self.add("DELETE", path, handler)

    def match(self, method: str, path: str) -> tuple[Callable, dict[str, str]] | None:
        for (_, _), (pattern, param_names, handler) in self._routes.items():
            match = pattern.match(path)
            if match:
                params = {name: match.group(name) for name in param_names}
                return handler, params
        return None

    @staticmethod
    def _compile_path(path: str) -> tuple[re.Pattern, list[str]]:
        param_names = []
        pattern = "^"
        i = 0
        while i < len(path):
            if path[i] == "{" and "}" in path[i:]:
                end = path.index("}", i)
                param_name = path[i + 1:end]
                param_names.append(param_name)
                pattern += f"(?P<{param_name}>[^/]+)"
                i = end + 1
            else:
                pattern += re.escape(path[i])
                i += 1
        pattern += "$"
        return re.compile(pattern), param_names
