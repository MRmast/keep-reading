"""Failure Handler Agent - 失败处理 Agent

分析失败任务的执行轨迹，判断失败类型，决定重试策略。
参考 Claude Code 的失败处理模式：
- 记录完整错误上下文
- 分类失败原因
- 智能决定重试/跳过/告警
"""
import traceback

from agents.base import AgentConfig, BaseAgent


class FailureHandlerAgent(BaseAgent):
    """失败处理 Agent"""

    AGENT_TYPE = "failure_handler"
    DEFAULT_CAPABILITIES = ["trace.read", "llm.call", "db.query"]

    FAILURE_DIAGNOSIS_PROMPT = """You are a failure analysis expert for AI agent systems.

Analyze the following execution failure and determine the best recovery action.

Agent Type: {agent_type}
Task: {task}
Error Type: {error_type}
Error Message: {error_message}
Stack Trace:
```
{stack_trace}
```

Execution History:
{history}

Classify the failure and recommend action:

Return JSON:
{{
  "failure_type": "transient" | "permanent" | "resource" | "logic" | "network" | "timeout" | "unknown",
  "recoverable": true/false,
  "retry_recommended": true/false,
  "max_retries": 0-5,
  "retry_delay_seconds": 0-300,
  "escalate": true/false,
  "root_cause": "brief description of root cause",
  "mitigation": "suggested fix or workaround",
  "confidence": 0.0-1.0
}}

Failure type definitions:
- transient: temporary issue (rate limit, brief network glitch) -> retry
- permanent: unrecoverable error (bad input, missing data) -> skip/alert
- resource: out of memory, disk full, API quota exceeded -> retry with backoff
- logic: code bug, assertion failure -> escalate, do not retry
- network: connection error, DNS failure -> retry with exponential backoff
- timeout: operation took too long -> retry with longer timeout or smaller batch
- unknown: cannot determine -> retry once, then escalate"""

    async def run(self, trace: dict = None, **kwargs) -> dict:
        trace = trace or {}

        agent_type = trace.get("agent_type", "unknown")
        task = trace.get("task", "unknown")
        error_type = trace.get("error_type", "Unknown")
        error_message = trace.get("error_message", "")
        stack_trace = trace.get("stack_trace", "")
        history = trace.get("history", "")

        prompt = self.FAILURE_DIAGNOSIS_PROMPT.format(
            agent_type=agent_type,
            task=task,
            error_type=error_type,
            error_message=error_message,
            stack_trace=stack_trace[:3000],
            history=history,
        )

        diagnosis_text = await self.kernel.run(
            prompt,
            system_prompt="You are a system reliability engineer specializing in AI agent failure analysis.",
            model_type="deep",
        )

        diagnosis = self._parse_diagnosis(diagnosis_text)
        diagnosis["trace_id"] = trace.get("trace_id", "")
        diagnosis["agent_type"] = agent_type
        diagnosis["task"] = task
        return diagnosis

    def _parse_diagnosis(self, text: str) -> dict:
        import json
        import re
        try:
            match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
            if match:
                text = match.group(1)
            data = json.loads(text.strip())
            return {
                "failure_type": data.get("failure_type", "unknown"),
                "recoverable": data.get("recoverable", False),
                "retry_recommended": data.get("retry_recommended", False),
                "max_retries": int(data.get("max_retries", 0)),
                "retry_delay_seconds": int(data.get("retry_delay_seconds", 60)),
                "escalate": data.get("escalate", False),
                "root_cause": data.get("root_cause", ""),
                "mitigation": data.get("mitigation", ""),
                "confidence": float(data.get("confidence", 0.5)),
                "raw": text,
            }
        except Exception:
            return {
                "failure_type": "unknown",
                "recoverable": False,
                "retry_recommended": False,
                "max_retries": 0,
                "retry_delay_seconds": 0,
                "escalate": True,
                "root_cause": f"Failed to parse diagnosis: {text[:200]}",
                "mitigation": "Manual review required",
                "confidence": 0.0,
                "raw": text,
            }
