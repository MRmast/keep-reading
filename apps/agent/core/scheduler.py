"""Task Scheduler - OpenClaw-style timer system

Supports:
- One-shot delayed tasks
- Periodic interval tasks
- Cron-like scheduling
- Integration with Agent Bus and Harness
"""
import asyncio
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

from application.ports.infrastructure import ILogger, IScheduler, IStorage
from infrastructure.logging import get_logger


class ScheduleType(str, Enum):
    ONCE = "once"           # Run once after delay
    INTERVAL = "interval"   # Run every N seconds
    CRON = "cron"           # Cron-like (simplified)
    DAILY = "daily"         # Run at specific time daily


@dataclass
class ScheduledTask:
    id: str
    name: str
    task_type: str          # "agent", "bus_event", "skill", "function"
    schedule_type: ScheduleType
    schedule_config: dict   # {delay: 60} | {interval: 3600} | {cron: "0 9 * * *"} | {hour: 9, minute: 0}
    payload: dict           # {agent_type: "crawler", params: {...}}
    enabled: bool = True
    run_count: int = 0
    error_count: int = 0
    last_run: float = 0.0
    next_run: float = 0.0
    created_at: float = field(default_factory=time.time)
    max_retries: int = 3
    timeout: int = 300

    def compute_next_run(self) -> float:
        """Calculate next execution timestamp"""
        now = time.time()
        cfg = self.schedule_config

        if self.schedule_type == ScheduleType.ONCE:
            if self.run_count == 0:
                return now + cfg.get("delay", 0)
            return 0  # Never run again

        elif self.schedule_type == ScheduleType.INTERVAL:
            interval = cfg.get("interval", 3600)
            if self.last_run == 0:
                return now + cfg.get("initial_delay", 0)
            return self.last_run + interval

        elif self.schedule_type == ScheduleType.DAILY:
            hour = cfg.get("hour", 0)
            minute = cfg.get("minute", 0)
            target = _next_daily_timestamp(hour, minute)
            return target

        elif self.schedule_type == ScheduleType.CRON:
            # Simplified cron: "minute hour day month dow"
            cron = cfg.get("cron", "0 * * * *")
            return _parse_cron_next(cron)

        return 0


class Scheduler(IScheduler):
    """OpenClaw-style task scheduler

    Manages timed/periodic task execution with persistence.
    Tasks can trigger agents, publish bus events, or execute skills.
    """

    def __init__(self, storage: IStorage = None, logger: ILogger = None):
        self._tasks: dict[str, ScheduledTask] = {}
        self._running = False
        self._scheduler_task: asyncio.Task | None = None
        self._handlers: dict[str, Callable] = {}
        self._storage = storage
        self._logger = logger or get_logger(__name__)
        self._load_tasks()

    def _load_tasks(self) -> None:
        """Load scheduled tasks from database"""
        if not self._storage:
            return
        try:
            rows = self._storage.fetchall(
                "SELECT * FROM scheduled_tasks WHERE enabled = 1"
            )
            for row in rows:
                task = self._row_to_task(row)
                self._tasks[task.id] = task
        except Exception as e:
            self._logger.error("[Scheduler] Failed to load tasks: %s", e)

    def _row_to_task(self, row: dict) -> ScheduledTask:
        import json
        return ScheduledTask(
            id=row["id"],
            name=row["name"],
            task_type=row["task_type"],
            schedule_type=ScheduleType(row["schedule_type"]),
            schedule_config=json.loads(row["schedule_config"] or "{}"),
            payload=json.loads(row["payload"] or "{}"),
            enabled=bool(row.get("enabled", 1)),
            run_count=row.get("run_count", 0) or 0,
            error_count=row.get("error_count", 0) or 0,
            last_run=row.get("last_run", 0.0) or 0.0,
            next_run=row.get("next_run", 0.0) or 0.0,
            max_retries=row.get("max_retries", 3) or 3,
            timeout=row.get("timeout", 300) or 300,
        )

    def _save_task(self, task: ScheduledTask) -> None:
        """Persist task to database"""
        if not self._storage:
            return
        import json
        import datetime
        created_at = datetime.datetime.fromtimestamp(task.created_at).isoformat()
        self._storage.execute(
            """INSERT OR REPLACE INTO scheduled_tasks
            (id, name, task_type, schedule_type, schedule_config, payload,
             enabled, run_count, error_count, last_run, next_run, max_retries, timeout, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (task.id, task.name, task.task_type, task.schedule_type.value,
             json.dumps(task.schedule_config), json.dumps(task.payload),
             int(task.enabled), task.run_count, task.error_count,
             task.last_run, task.next_run, task.max_retries, task.timeout, created_at),
        )

    def register_handler(self, task_type: str, handler: Callable) -> None:
        """Register a handler for a task type"""
        self._handlers[task_type] = handler
        self._logger.info("[Scheduler] Registered handler for: %s", task_type)

    def add_task(self, task: ScheduledTask) -> str:
        """Add a new scheduled task"""
        task.next_run = task.compute_next_run()
        self._tasks[task.id] = task
        self._save_task(task)
        self._logger.info("[Scheduler] Added task: %s (%s)", task.name, task.schedule_type.value)
        return task.id

    def create_task(self, name: str, task_type: str, schedule_type: str,
                    schedule_config: dict, payload: dict, **kwargs) -> str:
        """Convenience method to create and add a task"""
        task = ScheduledTask(
            id=str(uuid.uuid4()),
            name=name,
            task_type=task_type,
            schedule_type=ScheduleType(schedule_type),
            schedule_config=schedule_config,
            payload=payload,
            **kwargs,
        )
        return self.add_task(task)

    def delete_task(self, task_id: str) -> bool:
        """Remove a scheduled task"""
        if task_id in self._tasks:
            del self._tasks[task_id]
            if self._storage:
                self._storage.execute("DELETE FROM scheduled_tasks WHERE id = ?", (task_id,))
            return True
        return False

    def pause_task(self, task_id: str) -> bool:
        """Pause a task"""
        task = self._tasks.get(task_id)
        if task:
            task.enabled = False
            self._save_task(task)
            return True
        return False

    def resume_task(self, task_id: str) -> bool:
        """Resume a paused task"""
        task = self._tasks.get(task_id)
        if task:
            task.enabled = True
            task.next_run = task.compute_next_run()
            self._save_task(task)
            return True
        return False

    def get_task(self, task_id: str) -> ScheduledTask | None:
        return self._tasks.get(task_id)

    def list_tasks(self) -> list[ScheduledTask]:
        return list(self._tasks.values())

    async def start(self) -> None:
        """Start the scheduler loop"""
        self._running = True
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())
        self._logger.info("[Scheduler] Started")

    async def stop(self) -> None:
        """Stop the scheduler loop"""
        self._running = False
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        self._logger.info("[Scheduler] Stopped")

    async def _scheduler_loop(self) -> None:
        """Main scheduler loop - checks for due tasks every second"""
        while self._running:
            try:
                now = time.time()
                due_tasks = [
                    t for t in self._tasks.values()
                    if t.enabled and t.next_run > 0 and t.next_run <= now
                ]

                for task in due_tasks:
                    asyncio.create_task(self._execute_task(task))

                await asyncio.sleep(1)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self._logger.error("[Scheduler] Loop error: %s", e)
                await asyncio.sleep(5)

    async def _execute_task(self, task: ScheduledTask) -> None:
        """Execute a single task"""
        self._logger.info("[Scheduler] Executing task: %s", task.name)
        task.last_run = time.time()
        task.run_count += 1

        handler = self._handlers.get(task.task_type)
        if not handler:
            self._logger.warning("[Scheduler] No handler for task type: %s", task.task_type)
            task.error_count += 1
            self._save_task(task)
            return

        try:
            await asyncio.wait_for(
                handler(task.payload),
                timeout=task.timeout,
            )
        except asyncio.TimeoutError:
            self._logger.warning("[Scheduler] Task timeout: %s", task.name)
            task.error_count += 1
        except Exception as e:
            self._logger.error("[Scheduler] Task error: %s - %s", task.name, e)
            task.error_count += 1

        # Recompute next run for recurring tasks
        task.next_run = task.compute_next_run()
        self._save_task(task)

    async def trigger_now(self, task_id: str) -> bool:
        """Manually trigger a task immediately"""
        task = self._tasks.get(task_id)
        if not task:
            return False
        asyncio.create_task(self._execute_task(task))
        return True

    def get_stats(self) -> dict:
        """Get scheduler statistics"""
        return {
            "total_tasks": len(self._tasks),
            "enabled": sum(1 for t in self._tasks.values() if t.enabled),
            "total_runs": sum(t.run_count for t in self._tasks.values()),
            "total_errors": sum(t.error_count for t in self._tasks.values()),
        }


def _next_daily_timestamp(hour: int, minute: int) -> float:
    """Calculate next occurrence of given hour:minute"""
    import datetime
    now = datetime.datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += datetime.timedelta(days=1)
    return target.timestamp()


def _parse_cron_next(cron: str) -> float:
    """Simplified cron parser - returns next occurrence"""
    import datetime
    parts = cron.split()
    if len(parts) != 5:
        return time.time() + 3600

    minute, hour, day, month, dow = parts
    now = datetime.datetime.now()

    # Very simplified: handle "* * * * *" (every minute) and specific hour/minute
    if minute == "*" and hour == "*":
        return time.time() + 60

    try:
        target_minute = int(minute) if minute != "*" else 0
        target_hour = int(hour) if hour != "*" else 0
        target = now.replace(hour=target_hour, minute=target_minute, second=0, microsecond=0)
        if target <= now:
            target += datetime.timedelta(hours=1) if hour != "*" else datetime.timedelta(minutes=1)
        return target.timestamp()
    except ValueError:
        return time.time() + 3600
