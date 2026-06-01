"""Shared test configuration."""
import asyncio
import sys
from pathlib import Path

import pytest

# Add agents-service to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_session_id():
    return "test-session-123"


@pytest.fixture
def user_message():
    from shared.a2a.message import A2AMessage
    return A2AMessage.user_text("Скільки коштує навчання?")
