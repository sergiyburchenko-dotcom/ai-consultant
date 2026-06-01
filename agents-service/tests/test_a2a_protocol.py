"""Test A2A protocol types."""
import pytest

from shared.a2a.agent_card import AgentCard, AgentSkill, AgentCapabilities
from shared.a2a.message import A2AMessage, Role, TextPart
from shared.a2a.task import Task, TaskState, TaskStatus, Artifact, TERMINAL_STATES
from shared.a2a.jsonrpc import JSONRPCRequest, JSONRPCResponse, JSONRPCErrorCode


def test_message_user_text():
    msg = A2AMessage.user_text("Hello")
    assert msg.role == Role.USER
    assert len(msg.parts) == 1
    assert isinstance(msg.parts[0], TextPart)
    assert msg.text_content() == "Hello"


def test_message_agent_text():
    msg = A2AMessage.agent_text("Відповідь")
    assert msg.role == Role.AGENT
    assert msg.text_content() == "Відповідь"


def test_task_creation():
    task = Task(session_id="s1")
    assert task.id is not None
    assert task.status.state == TaskState.PENDING
    assert not task.is_terminal()


def test_task_terminal_states():
    task = Task()
    task.update_status(TaskState.COMPLETED)
    assert task.is_terminal()

    task.update_status(TaskState.WORKING)
    assert not task.is_terminal()


def test_task_add_artifact():
    task = Task()
    art = Artifact(type="text", content="test")
    task.add_artifact(art)
    assert len(task.artifacts) == 1


def test_agent_card():
    card = AgentCard(
        name="test",
        description="test",
        url="http://test:8000",
        skills=[AgentSkill(id="s1", name="Skill 1", description="...")],
    )
    assert card.name == "test"
    assert len(card.skills) == 1
    assert card.capabilities.streaming is True


def test_jsonrpc_request():
    req = JSONRPCRequest(
        id="req-1",
        method="tasks/send",
        params={"foo": "bar"},
    )
    assert req.jsonrpc == "2.0"
    assert req.method == "tasks/send"


def test_jsonrpc_response_success():
    resp = JSONRPCResponse.success("req-1", {"task": "data"})
    assert resp.id == "req-1"
    assert resp.error is None
    assert resp.result == {"task": "data"}


def test_jsonrpc_response_failure():
    resp = JSONRPCResponse.failure(
        "req-1",
        JSONRPCErrorCode.METHOD_NOT_FOUND,
        "Method not found",
    )
    assert resp.id == "req-1"
    assert resp.result is None
    assert resp.error.code == JSONRPCErrorCode.METHOD_NOT_FOUND


def test_terminal_states_complete():
    assert TaskState.COMPLETED in TERMINAL_STATES
    assert TaskState.FAILED in TERMINAL_STATES
    assert TaskState.WORKING not in TERMINAL_STATES
    assert TaskState.PENDING not in TERMINAL_STATES
