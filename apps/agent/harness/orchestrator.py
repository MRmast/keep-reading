"""Agent Orchestrator - 工作流编排器"""
import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any

from application.ports.infrastructure import IAgentHarness
from application.services.orchestrator_service import WorkflowPostProcessor
from infrastructure.logging import get_logger


@dataclass
class WorkflowStep:
    """工作流步骤"""
    id: str
    name: str
    agent_type: str
    params: dict = field(default_factory=dict)
    dependencies: list[str] = field(default_factory=list)
    result: Any = None
    error: str = ""
    status: str = "pending"


@dataclass
class Workflow:
    """工作流"""
    id: str
    name: str
    steps: list[WorkflowStep]
    status: str = "pending"
    results: dict = field(default_factory=dict)
    created_at: str = ""


class AgentOrchestrator:
    """
    Agent Orchestrator

    纯工作流引擎：
    1. 解析工作流图
    2. 拓扑排序确定执行顺序
    3. 并行执行无依赖的步骤
    4. 等待依赖完成后执行后续步骤
    5. 聚合结果

    后处理逻辑（审核、失败诊断）通过注入的 WorkflowPostProcessor 委托。
    """

    def __init__(
        self,
        harness: IAgentHarness,
        post_processor: WorkflowPostProcessor | None = None,
    ):
        self._harness = harness
        self._post_processor = post_processor
        self._workflows: dict[str, Workflow] = {}
        self._logger = get_logger(__name__)

    def create_workflow(self, name: str, steps: list[WorkflowStep]) -> Workflow:
        """创建工作流"""
        workflow = Workflow(
            id=str(uuid.uuid4()),
            name=name,
            steps=steps,
        )
        self._workflows[workflow.id] = workflow
        return workflow

    async def execute_workflow(self, workflow_id: str) -> dict:
        """执行工作流"""
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        workflow.status = "running"
        execution_order = self._topological_sort(workflow.steps)

        completed_steps: set[str] = set()
        all_results = {}

        for batch in execution_order:
            tasks = []
            for step_id in batch:
                step = next(s for s in workflow.steps if s.id == step_id)
                task = self._execute_step(step, all_results)
                tasks.append(task)

            batch_results = await asyncio.gather(*tasks, return_exceptions=True)

            for step_id, result in zip(batch, batch_results):
                step = next(s for s in workflow.steps if s.id == step_id)
                if isinstance(result, Exception):
                    step.status = "failed"
                    step.error = str(result)
                    if self._post_processor:
                        await self._post_processor.handle_failure(step, result)
                else:
                    step.status = "completed"
                    step.result = result
                    all_results[step_id] = result
                    completed_steps.add(step_id)
                    if self._post_processor:
                        await self._post_processor.review_step(step, result)

        failed_steps = [s for s in workflow.steps if s.status == "failed"]
        workflow.status = "partial" if (completed_steps and failed_steps) else ("failed" if failed_steps else "completed")
        workflow.results = all_results

        return {
            "workflow_id": workflow_id,
            "status": workflow.status,
            "results": all_results,
            "failed_steps": [{"id": s.id, "error": s.error} for s in failed_steps],
        }

    async def _execute_step(self, step: WorkflowStep, previous_results: dict) -> Any:
        """执行单个步骤"""
        params = {**step.params}
        for dep_id in step.dependencies:
            if dep_id in previous_results:
                params[f"_{dep_id}_result"] = previous_results[dep_id]

        instance = await self._harness.spawn(step.agent_type, params)
        try:
            agent = instance.metadata.get("agent")
            if agent:
                result = await self._harness.execute(instance.id, agent.run, **params)
            else:
                result = {"agent_id": instance.id, "status": "spawned"}
            await self._harness.kill(instance.id)
            return result
        except Exception as e:
            await self._harness.kill(instance.id)
            return e

    def _topological_sort(self, steps: list[WorkflowStep]) -> list[list[str]]:
        """拓扑排序：返回按批次分组的有序步骤 ID"""
        in_degree = {s.id: 0 for s in steps}
        dependents = {s.id: [] for s in steps}

        for step in steps:
            for dep in step.dependencies:
                if dep in in_degree:
                    in_degree[step.id] += 1
                    dependents[dep].append(step.id)

        batches = []
        remaining = set(in_degree.keys())

        while remaining:
            ready = [sid for sid in remaining if in_degree[sid] == 0]
            if not ready:
                raise ValueError("Circular dependency detected in workflow")
            batches.append(ready)
            for sid in ready:
                remaining.remove(sid)
                for dep in dependents[sid]:
                    in_degree[dep] -= 1

        return batches

    def get_workflow(self, workflow_id: str) -> Workflow | None:
        return self._workflows.get(workflow_id)

    def list_workflows(self) -> list[Workflow]:
        return list(self._workflows.values())
