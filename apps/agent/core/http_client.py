"""手动 HTTP 客户端"""
import json
from typing import Any

import httpx


class ManualResponse:
    def __init__(self, response: httpx.Response):
        self.status = response.status_code
        self.headers = dict(response.headers)
        self.text = response.text
        self._json = None

    def json(self) -> Any:
        if self._json is None:
            self._json = json.loads(self.text)
        return self._json


class ManualHTTPClient:
    def __init__(self, timeout: float = 30.0):
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(timeout))

    async def get(self, url: str, headers: dict | None = None, params: dict | None = None) -> ManualResponse:
        response = await self._client.get(url, headers=headers, params=params)
        return ManualResponse(response)

    async def post(self, url: str, headers: dict | None = None, json: dict | None = None, data: dict | None = None) -> ManualResponse:
        response = await self._client.post(url, headers=headers, json=json, data=data)
        return ManualResponse(response)

    async def download(self, url: str, save_path: str, headers: dict | None = None) -> str:
        import os
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        async with self._client.stream("GET", url, headers=headers, follow_redirects=True) as response:
            response.raise_for_status()
            with open(save_path, "wb") as f:
                async for chunk in response.aiter_bytes():
                    f.write(chunk)
        return save_path

    async def close(self) -> None:
        await self._client.aclose()
