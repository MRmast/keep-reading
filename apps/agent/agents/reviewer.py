"""Reviewer Agent - 审核员 Agent

对论文操作结果进行质量审核，判断是否正确、完整、合理。
使用 Deep 模型进行深度评估。
"""
from agents.base import AgentConfig, BaseAgent


class ReviewerAgent(BaseAgent):
    """审核员 Agent"""

    AGENT_TYPE = "reviewer"
    DEFAULT_CAPABILITIES = ["audit.read", "llm.call", "db.query"]

    REVIEW_PROMPT = """You are a strict quality reviewer for academic paper processing results.

Operation Type: {operation}
Paper ID: {paper_id}

Operation Result:
```json
{result_json}
```

Please review the result carefully and judge:
1. Is the result structurally correct? (required fields present, valid formats)
2. Is the content reasonable and consistent? (no contradictions, plausible scores)
3. Is the analysis depth adequate? (sufficient detail, not too shallow)
4. Are there any hallucinations or fabricated information?

Return a JSON object:
{{
  "passed": true/false,
  "score": 0-10,
  "issues": ["issue description 1", "issue description 2"],
  "suggestions": ["suggestion 1", "suggestion 2"],
  "severity": "minor" | "major" | "critical"
}}

Rules:
- passed=true only if score >= 7 and no critical issues
- severity=critical means the result must be rejected and redone
- severity=major means significant problems but may be fixable
- severity=minor means small issues that can be noted"""

    async def run(self, operation: str = "", paper_id: str = "", result: dict = None, **kwargs) -> dict:
        result = result or {}

        if operation == "analyze":
            return await self._review_analysis(paper_id, result)
        elif operation == "translate":
            return await self._review_translation(paper_id, result)
        elif operation == "crawl":
            return await self._review_crawl(paper_id, result)
        elif operation == "compare":
            return await self._review_comparison(paper_id, result)
        else:
            # Generic review for unknown operations
            return await self._generic_review(operation, paper_id, result)

    async def _review_analysis(self, paper_id: str, result: dict) -> dict:
        import json
        prompt = self.REVIEW_PROMPT.format(
            operation="paper analysis",
            paper_id=paper_id,
            result_json=json.dumps(result, ensure_ascii=False, indent=2),
        )
        review_text = await self.kernel.run(
            prompt,
            system_prompt="You are a strict academic paper quality reviewer.",
            model_type="deep",
        )
        return self._parse_review(review_text)

    async def _review_translation(self, paper_id: str, result: dict) -> dict:
        import json
        prompt = f"""Review the translation result for paper {paper_id}.

Translation Result:
```json
{json.dumps(result, ensure_ascii=False, indent=2)}
```

Judge:
1. Is the translation accurate and faithful to the original?
2. Is the terminology consistent and appropriate?
3. Is the language natural and fluent?

Return JSON: {{"passed": bool, "score": 0-10, "issues": [], "suggestions": [], "severity": "minor|major|critical"}}"""
        review_text = await self.kernel.run(
            prompt,
            system_prompt="You are a bilingual academic translation reviewer.",
            model_type="deep",
        )
        return self._parse_review(review_text)

    async def _review_crawl(self, paper_id: str, result: dict) -> dict:
        import json
        prompt = f"""Review the paper crawl result for paper {paper_id}.

Crawl Result:
```json
{json.dumps(result, ensure_ascii=False, indent=2)}
```

Judge:
1. Are all required metadata fields present? (title, authors, abstract, pdf_url)
2. Is the abstract complete and meaningful?
3. Are authors properly formatted?

Return JSON: {{"passed": bool, "score": 0-10, "issues": [], "suggestions": [], "severity": "minor|major|critical"}}"""
        review_text = await self.kernel.run(
            prompt,
            system_prompt="You are a data quality reviewer for academic paper metadata.",
            model_type="deep",
        )
        return self._parse_review(review_text)

    async def _review_comparison(self, paper_id: str, result: dict) -> dict:
        import json
        prompt = f"""Review the paper comparison result.

Comparison Result:
```json
{json.dumps(result, ensure_ascii=False, indent=2)}
```

Judge:
1. Are the comparisons fair and balanced?
2. Are the similarities and differences accurately identified?
3. Is the synthesis insightful?

Return JSON: {{"passed": bool, "score": 0-10, "issues": [], "suggestions": [], "severity": "minor|major|critical"}}"""
        review_text = await self.kernel.run(
            prompt,
            system_prompt="You are an academic comparison reviewer.",
            model_type="deep",
        )
        return self._parse_review(review_text)

    async def _generic_review(self, operation: str, paper_id: str, result: dict) -> dict:
        import json
        prompt = f"""Review the result of operation '{operation}' for paper {paper_id}.

Result:
```json
{json.dumps(result, ensure_ascii=False, indent=2)}
```

Judge the quality and correctness. Return JSON: {{"passed": bool, "score": 0-10, "issues": [], "suggestions": [], "severity": "minor|major|critical"}}"""
        review_text = await self.kernel.run(
            prompt,
            system_prompt="You are a quality reviewer.",
            model_type="deep",
        )
        return self._parse_review(review_text)

    def _parse_review(self, text: str) -> dict:
        """Parse LLM review response into structured dict"""
        import json
        import re
        try:
            # Try to extract JSON from markdown code block
            match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
            if match:
                text = match.group(1)
            data = json.loads(text.strip())
            return {
                "passed": data.get("passed", False),
                "score": float(data.get("score", 0)),
                "issues": data.get("issues", []),
                "suggestions": data.get("suggestions", []),
                "severity": data.get("severity", "major"),
                "raw": text,
            }
        except Exception:
            return {
                "passed": False,
                "score": 0,
                "issues": [f"Failed to parse review response: {text[:200]}"],
                "suggestions": [],
                "severity": "critical",
                "raw": text,
            }
