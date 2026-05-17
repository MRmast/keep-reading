"""Web Search Tool"""
import json
import re

from agent_framework.tool import Tool, ToolParameter, ToolResult
from core.http_client import ManualHTTPClient


class WebSearchTool(Tool):
    name = "web_search"
    description = "Search web using DuckDuckGo"
    parameters = [
        ToolParameter(name="query", type="string", description="Search query"),
        ToolParameter(name="num_results", type="string", description="Result count", required=False),
    ]

    def __init__(self):
        self._client = ManualHTTPClient()

    async def execute(self, query: str, num_results: str = "5") -> ToolResult:
        try:
            limit = int(num_results) if num_results else 5
            r = await self._client.post("https://html.duckduckgo.com/html/", data={"q": query})
            results = []
            pattern = r'<a[^>]*class="result__a"[^>]*href="([^"]*)"[^>]*>([^&<]+)</a>'
            for link, title in re.findall(pattern, r.text)[:limit]:
                if link.startswith("//"):
                    link = "https:" + link
                results.append({"title": title.strip(), "link": link})
            return ToolResult(success=True, data=json.dumps(results))
        except Exception as e:
            return ToolResult(success=False, error=str(e))
