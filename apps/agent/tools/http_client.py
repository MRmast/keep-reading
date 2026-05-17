"""HTTP Client Tool"""
import json

from agent_framework.tool import Tool, ToolParameter, ToolResult
from core.http_client import ManualHTTPClient


class HttpClientTool(Tool):
    name = "http_request"
    description = "Make HTTP requests"
    parameters = [
        ToolParameter(name="url", type="string", description="URL"),
        ToolParameter(name="method", type="string", description="Method", enum=["GET", "POST", "PUT", "DELETE"]),
        ToolParameter(name="headers", type="string", description="JSON headers", required=False),
        ToolParameter(name="body", type="string", description="JSON body", required=False),
    ]

    def __init__(self):
        self._client = ManualHTTPClient()

    async def execute(self, url: str, method: str = "GET", headers: str = "", body: str = "") -> ToolResult:
        try:
            h = json.loads(headers) if headers else {}
            b = json.loads(body) if body else None
            if method == "GET":
                r = await self._client.get(url, headers=h)
            elif method == "POST":
                r = await self._client.post(url, headers=h, json=b)
            else:
                return ToolResult(success=False, error=f"Method: {method}")
            return ToolResult(success=True, data={"status": r.status, "body": r.text})
        except Exception as e:
            return ToolResult(success=False, error=str(e))
