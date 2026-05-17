"""FileSystem Tool"""
import json
import os

from agent_framework.tool import Tool, ToolParameter, ToolResult


class FileSystemTool(Tool):
    name = "file_system"
    description = "Read, write, list, and manage local files"
    parameters = [
        ToolParameter(name="operation", type="string", description="Operation type", enum=["read", "write", "list", "exists", "mkdir", "delete"]),
        ToolParameter(name="path", type="string", description="File or directory path"),
        ToolParameter(name="content", type="string", description="Content to write", required=False),
    ]

    def __init__(self, allowed_dirs: list[str] = None):
        self.allowed_dirs = allowed_dirs or [".", "papers", "data", "uploads"]

    def _validate_path(self, path: str) -> str:
        abs_path = os.path.abspath(path)
        for allowed in self.allowed_dirs:
            if abs_path.startswith(os.path.abspath(allowed)):
                return abs_path
        raise PermissionError(f"Path not allowed: {path}")

    async def execute(self, operation: str, path: str, content: str = "") -> ToolResult:
        try:
            safe_path = self._validate_path(path)
            if operation == "read":
                with open(safe_path, "r", encoding="utf-8") as f:
                    return ToolResult(success=True, data=f.read())
            elif operation == "write":
                os.makedirs(os.path.dirname(safe_path), exist_ok=True)
                with open(safe_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return ToolResult(success=True, data=f"Written to {path}")
            elif operation == "list":
                return ToolResult(success=True, data=json.dumps(os.listdir(safe_path)))
            elif operation == "exists":
                return ToolResult(success=True, data={"exists": os.path.exists(safe_path)})
            elif operation == "mkdir":
                os.makedirs(safe_path, exist_ok=True)
                return ToolResult(success=True, data=f"Created: {path}")
            elif operation == "delete":
                if os.path.isfile(safe_path):
                    os.remove(safe_path)
                elif os.path.isdir(safe_path):
                    os.rmdir(safe_path)
                return ToolResult(success=True, data=f"Deleted: {path}")
            return ToolResult(success=False, error=f"Unknown: {operation}")
        except Exception as e:
            return ToolResult(success=False, error=str(e))
