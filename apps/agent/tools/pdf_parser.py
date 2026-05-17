"""PDF Parser Tool"""
import os

from agent_framework.tool import Tool, ToolParameter, ToolResult


class PDFParserTool(Tool):
    name = "pdf_parser"
    description = "Extract text from PDF"
    parameters = [
        ToolParameter(name="path", type="string", description="PDF path"),
        ToolParameter(name="pages", type="string", description="Page numbers", required=False),
    ]

    async def execute(self, path: str, pages: str = "") -> ToolResult:
        try:
            if not os.path.exists(path):
                return ToolResult(success=False, error=f"Not found: {path}")
            from PyPDF2 import PdfReader
            reader = PdfReader(path)
            total = len(reader.pages)
            page_indices = list(range(total)) if not pages else [int(p)-1 for p in pages.split(",")]
            texts = []
            for idx in page_indices:
                if idx < total:
                    text = reader.pages[idx].extract_text()
                    if text:
                        texts.append(f"--- Page {idx+1} ---\n{text}")
            return ToolResult(success=True, data={
                "text": "\n\n".join(texts),
                "pages": total,
            })
        except Exception as e:
            return ToolResult(success=False, error=str(e))
