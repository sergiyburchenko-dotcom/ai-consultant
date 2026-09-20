"""Task manager — handles task lifecycle, persistence, and status notifications."""
import asyncio
from collections.abc import Callable
from uuid import uuid4

from shared.a2a.message import A2AMessage
from shared.a2a.task import (
    Artifact,
    Task,
    TaskState,
    TaskStatus,
)
from shared.logging import get_logger

logger = get_logger(__name__)


class TaskManager:
    """Manages A2A task lifecycle."""

    def __init__(self, max_concurrent: int = 10):
        self.tasks: dict[str, Task] = {}
        self._executors: dict[str, Callable] = {}
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._bg_tasks: set[asyncio.Task] = set()
        self._subscribers: dict[str, list[asyncio.Queue]] = {}

    def register_executor(self, method: str, fn: Callable) -> None:
        """Register function for method (e.g., 'tasks/send')."""
        self._executors[method] = fn

    def get_task(self, task_id: str) -> Task | None:
        return self.tasks.get(task_id)

    def list_tasks(self, session_id: str | None = None) -> list[Task]:
        if session_id:
            return [t for t in self.tasks.values() if t.session_id == session_id]
        return list(self.tasks.values())

    async def send_task(
        self,
        message: A2AMessage,
        session_id: str | None = None,
        task_id: str | None = None,
        executor: Callable | None = None,
    ) -> Task:
        """Submit a task for execution."""
        task = Task(
            id=task_id or uuid4().hex,
            session_id=session_id,
            status=TaskStatus(state=TaskState.QUEUED),
        )
        task.add_message(message)
        self.tasks[task.id] = task
        logger.info("task_created", task_id=task.id, session_id=session_id)

        # Schedule execution (tracked so the loop doesn't GC it)
        _t = asyncio.create_task(self._execute(task, executor))
        self._bg_tasks.add(_t)
        _t.add_done_callback(self._bg_tasks.discard)
        return task

    async def _execute(self, task: Task, executor: Callable | None) -> None:
        async with self._semaphore:
            task.update_status(TaskState.WORKING)
            await self._notify(task)

            try:
                executor = executor or self._executors.get("tasks/send")
                if not executor:
                    raise RuntimeError("No executor for task")

                # Run executor (returns response message)
                response = await executor(task)

                # Add response to history
                task.add_message(response)

                # Create artifact from response
                if response.text_content():
                    task.add_artifact(Artifact(
                        type="text",
                        title="Response",
                        content=response.text_content(),
                        metadata={"role": "agent"},
                    ))

                task.update_status(TaskState.COMPLETED, message=response)
                logger.info("task_completed", task_id=task.id)

            except asyncio.CancelledError:
                task.update_status(TaskState.CANCELED)
                logger.info("task_canceled", task_id=task.id)
                raise
            except Exception as e:
                task.update_status(
                    TaskState.FAILED,
                    message=A2AMessage.agent_text(f"Помилка: {e!s}"),
                )
                logger.error("task_failed", task_id=task.id, error=str(e))

            await self._notify(task)

    def subscribe(self, task_id: str) -> asyncio.Queue:
        """Subscribe to task updates."""
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(task_id, []).append(q)
        return q

    def unsubscribe(self, task_id: str, q: asyncio.Queue) -> None:
        subs = self._subscribers.get(task_id, [])
        if q in subs:
            subs.remove(q)

    async def _notify(self, task: Task) -> None:
        for q in self._subscribers.get(task.id, []):
            try:
                await q.put(task)
            except Exception as e:
                logger.warning("notify_failed", task_id=task.id, error=str(e))

    async def cancel_task(self, task_id: str) -> Task | None:
        task = self.tasks.get(task_id)
        if not task:
            return None
        if task.is_terminal():
            return task

        task.update_status(TaskState.CANCELED)
        await self._notify(task)
        return task

    def cleanup_terminal(self, max_age_seconds: int = 3600) -> int:
        """Remove old terminal tasks."""
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        to_remove = []
        for tid, task in self.tasks.items():
            if not task.is_terminal():
                continue
            try:
                updated = datetime.fromisoformat(task.updated_at.replace("Z", "+00:00"))
                if updated.tzinfo is None:
                    updated = updated.replace(tzinfo=timezone.utc)
                age = (now - updated).total_seconds()
                if age > max_age_seconds:
                    to_remove.append(tid)
            except Exception:
                pass

        for tid in to_remove:
            self.tasks.pop(tid, None)
            self._subscribers.pop(tid, None)

        return len(to_remove)
