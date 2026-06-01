"""Test task manager."""
import asyncio
import pytest
import pytest_asyncio

from shared.a2a.message import A2AMessage
from shared.a2a.task import TaskState


@pytest.mark.asyncio
async def test_create_and_complete_task():
    from agents.base.task_manager import TaskManager

    manager = TaskManager(max_concurrent=2)

    async def executor(task):
        await asyncio.sleep(0.05)
        return A2AMessage.agent_text("Hello back")

    msg = A2AMessage.user_text("Hello")
    task = await manager.send_task(msg, executor=executor)

    assert task.id is not None
    assert task.status.state in (TaskState.QUEUED, TaskState.WORKING, TaskState.COMPLETED)

    # Wait for completion
    for _ in range(20):
        await asyncio.sleep(0.05)
        task = manager.get_task(task.id)
        if task.is_terminal():
            break

    assert task.status.state == TaskState.COMPLETED
    assert task.status.message is not None
    assert len(task.artifacts) == 1
    assert task.artifacts[0].content == "Hello back"


@pytest.mark.asyncio
async def test_task_failure():
    from agents.base.task_manager import TaskManager

    manager = TaskManager()

    async def failing_executor(task):
        raise ValueError("Test error")

    msg = A2AMessage.user_text("Test")
    task = await manager.send_task(msg, executor=failing_executor)

    for _ in range(20):
        await asyncio.sleep(0.05)
        task = manager.get_task(task.id)
        if task.is_terminal():
            break

    assert task.status.state == TaskState.FAILED
    assert "Test error" in (task.status.message.text_content() if task.status.message else "")


@pytest.mark.asyncio
async def test_cancel_task():
    import asyncio
    from agents.base.task_manager import TaskManager
    from shared.a2a.task import Task

    manager = TaskManager()

    # Create task that won't complete on its own
    msg = A2AMessage.user_text("Slow")

    async def slow_executor(task):
        await asyncio.sleep(10)
        return A2AMessage.agent_text("Done")

    task = await manager.send_task(msg, executor=slow_executor)
    # Wait briefly to ensure it's working
    await asyncio.sleep(0.05)

    # Cancel
    cancelled = await manager.cancel_task(task.id)
    assert cancelled.status.state == TaskState.CANCELED


def test_cleanup_terminal():
    from agents.base.task_manager import TaskManager

    manager = TaskManager()
    # Add a fake terminal task
    task = Task()
    task.update_status(TaskState.COMPLETED)
    manager.tasks[task.id] = task

    removed = manager.cleanup_terminal(max_age_seconds=0)
    assert removed == 1
    assert task.id not in manager.tasks
