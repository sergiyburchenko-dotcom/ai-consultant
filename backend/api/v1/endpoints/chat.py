"""Chat endpoints: WebSocket + REST."""

import asyncio
import contextlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    WebSocket,
    WebSocketDisconnect,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.exceptions import AgentError
from core.logging import get_logger
from db.database import AsyncSessionLocal, get_db
from db.models.conversation import AgentType
from db.models.message import MessageRole
from db.models.session import Session, SessionStatus
from schemas.chat import (
    ChatRequest,
    ChatResponse,
)
from services import (
    orchestrator_client,
)

router = APIRouter(prefix="/chat", tags=["chat"])
logger = get_logger(__name__)


# ===========================
# Connection manager
# ===========================
class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
        self._lock = asyncio.Lock()

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        """Register connection (websocket already accepted by endpoint)."""
        async with self._lock:
            if len(self.active_connections) >= settings.WEBSOCKET_MAX_CONNECTIONS:
                await websocket.close(code=1008, reason="Max connections reached")
                return
            self.active_connections[session_id] = websocket
        logger.info("ws_connected", session_id=session_id, total=len(self.active_connections))

    async def disconnect(self, session_id: str) -> None:
        """Remove connection."""
        async with self._lock:
            self.active_connections.pop(session_id, None)
        logger.info("ws_disconnected", session_id=session_id, total=len(self.active_connections))

    async def send_message(self, session_id: str, message: dict) -> None:
        """Send message to specific connection."""
        ws = self.active_connections.get(session_id)
        if ws:
            await ws.send_json(message)


manager = ConnectionManager()

# Background tasks (DB saves) — tracked so the loop doesn't GC them (RUF006)
_bg_tasks: set = set()


def _spawn(coro):
    """Spawn a tracked fire-and-forget task."""
    task = asyncio.create_task(coro)
    _bg_tasks.add(task)
    task.add_done_callback(_bg_tasks.discard)
    return task


async def _ws_send(websocket: WebSocket, message: dict) -> bool:
    """Send JSON over WebSocket; return False if the socket already closed.

    Prevents 'Cannot call send once a close message has been sent' noise
    when the client disconnects mid-stream (P3-S1).
    """
    try:
        await websocket.send_json(message)
        return True
    except (RuntimeError, WebSocketDisconnect):
        logger.warning("ws_send_after_close", type=message.get("type"))
        return False


# ===========================
# Helpers
# ===========================
async def _save_message(
    db: AsyncSession,
    conversation_id: UUID,
    session_id: UUID,
    role: MessageRole,
    content: str,
    agent_type: AgentType | None = None,
    audio_url: str | None = None,
    video_url: str | None = None,
    sources: list | None = None,
    tokens_used: int | None = None,
    latency_ms: int | None = None,
) -> UUID:
    """Save message to database."""
    from db.models.message import Message

    metadata = {}
    if agent_type:
        metadata["agent_type"] = agent_type.value
    if audio_url:
        metadata["audio_url"] = audio_url
    if video_url:
        metadata["video_url"] = video_url
    if sources:
        metadata["sources"] = sources
    if tokens_used:
        metadata["tokens_used"] = tokens_used
    if latency_ms:
        metadata["latency_ms"] = latency_ms

    msg = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        metadata_json=metadata,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg.id


async def _get_or_create_conversation(
    db: AsyncSession,
    session_id: UUID,
    conversation_id: UUID | None = None,
    primary_agent: AgentType = AgentType.GENERAL,
) -> UUID:
    """Get existing or create new conversation."""
    from db.models.conversation import Conversation

    if conversation_id:
        result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
        conv = result.scalar_one_or_none()
        if conv:
            return conv.id

    conv = Conversation(
        user_id=session_id,
        agent_type=primary_agent,
        metadata_json={},
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv.id


# ===========================
# REST endpoints
# ===========================
@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """Send a chat message (non-streaming)."""
    # Get or create session
    from core.security import generate_session_token

    session_token = generate_session_token()
    now = datetime.now(timezone.utc)

    new_session = Session(
        token_hash=session_token,
        status=SessionStatus.ACTIVE,
        expires_at=(now + timedelta(hours=24)).replace(tzinfo=None),
    )
    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)

    # Get/create conversation
    conv_id = await _get_or_create_conversation(
        db=db,
        session_id=new_session.id,
        conversation_id=request.conversation_id,
    )

    # Save user message
    await _save_message(
        db=db,
        conversation_id=conv_id,
        session_id=new_session.id,
        role=MessageRole.USER,
        content=request.message,
    )

    # Call orchestrator
    start = datetime.now(timezone.utc)
    try:
        result = await orchestrator_client.send_task(
            message=request.message,
            session_id=str(new_session.id),
            conversation_id=str(conv_id),
            context=request.context,
            language=request.language,
        )

        rpc_result = result.get("result", {})
        artifacts = rpc_result.get("artifacts", [])
        response_text = ""
        for a in artifacts:
            if a.get("type") == "text":
                response_text += a.get("content", "")
        status = rpc_result.get("status", {})
        msg_metadata = (
            status.get("message", {}).get("metadata", {}) if status.get("message") else {}
        )
        agent_type_str = msg_metadata.get("agent", msg_metadata.get("agent_type", "general"))
        sources = rpc_result.get("metadata", {}).get("sources", [])

        # Convert agent type
        try:
            agent_type = AgentType(agent_type_str)
        except ValueError:
            agent_type = AgentType.GENERAL

    except Exception as e:
        logger.error("orchestrator_failed", error=str(e))
        raise AgentError(f"Orchestrator failed: {e!s}") from e

    latency_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)

    # Save assistant message
    assistant_msg_id = await _save_message(
        db=db,
        conversation_id=conv_id,
        session_id=new_session.id,
        role=MessageRole.ASSISTANT,
        content=response_text,
        agent_type=agent_type,
        sources=sources,
        latency_ms=latency_ms,
    )

    return ChatResponse(
        conversation_id=conv_id,
        message_id=assistant_msg_id,
        content=response_text,
        agent_type=agent_type.value,
        sources=sources,
        latency_ms=latency_ms,
    )


# ===========================
# WebSocket endpoint
# ===========================
@router.websocket("/ws")
async def chat_websocket(
    websocket: WebSocket,
    session_id: str | None = None,
):
    """WebSocket chat with streaming, TTS, and avatar."""
    await websocket.accept()

    # Create session
    async with AsyncSessionLocal() as db:
        from core.security import generate_session_token

        session_token = generate_session_token()
        now = datetime.now(timezone.utc)

        new_session = Session(
            token_hash=session_token,
            status=SessionStatus.ACTIVE,
            expires_at=(now + timedelta(hours=24)).replace(tzinfo=None),
        )
        db.add(new_session)
        await db.commit()
        await db.refresh(new_session)
        session_uuid = new_session.id
        session_id_str = str(session_uuid)

    # Register connection
    await manager.connect(session_id_str, websocket)

    # Send session info
    await websocket.send_json(
        {
            "type": "session",
            "session_id": session_id_str,
            "timestamp": now.isoformat(),
        }
    )

    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "error": "Invalid JSON",
                    }
                )
                continue

            msg_type = payload.get("type", "message")
            content = payload.get("message") or payload.get("content", "")
            stream = payload.get("stream", True)
            conv_id_str = payload.get("conversation_id") or payload.get("conversationId")
            language = payload.get("language", "uk")
            generate_avatar = payload.get("generate_avatar", True)

            if not content and msg_type != "ping":
                await websocket.send_json(
                    {
                        "type": "error",
                        "error": "Empty message",
                    }
                )
                continue

            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            # Convert conv_id
            conv_id: UUID | None = None
            if conv_id_str:
                with contextlib.suppress(ValueError):
                    conv_id = UUID(conv_id_str)

            # Process message
            await _process_ws_message(
                websocket=websocket,
                session_id=session_uuid,
                conversation_id=conv_id,
                current_conversation_ref=None,  # pass by ref in real impl
                message=content,
                language=language,
                stream=stream,
                generate_avatar=generate_avatar,
            )

    except WebSocketDisconnect:
        logger.info("ws_disconnect", session_id=session_id_str)
    except RuntimeError as e:
        # Socket closed mid-stream (client went away); _ws_send already
        # stopped sending. Not an error — just a gone client.
        logger.info("ws_closed_midstream", error=str(e), session_id=session_id_str)
    except Exception as e:
        logger.error(
            "ws_error",
            error_type=type(e).__name__,
            error=str(e),
            session_id=session_id_str,
        )
        await _ws_send(
            websocket,
            {
                "type": "error",
                "error": str(e),
            },
        )
    finally:
        await manager.disconnect(session_id_str)
        # Update session status
        try:
            async with AsyncSessionLocal() as db:
                from sqlalchemy import update

                await db.execute(
                    update(Session)
                    .where(Session.id == session_uuid)
                    .values(
                        status=SessionStatus.TERMINATED,
                    )
                )
                await db.commit()
        except Exception:
            pass


async def _process_ws_message(
    websocket: WebSocket,
    session_id: UUID,
    conversation_id: UUID | None,
    current_conversation_ref: list | None,  # [conv_id]
    message: str,
    language: str,
    stream: bool,
    generate_avatar: bool,
) -> None:
    """Process a WebSocket message: orchestrator -> save -> TTS -> avatar."""
    start = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as db:
        # Get or create conversation
        conv_id = await _get_or_create_conversation(
            db=db,
            session_id=session_id,
            conversation_id=conversation_id,
        )
        if current_conversation_ref is not None:
            current_conversation_ref[0] = conv_id

        # Save user message (async, non-blocking)
        async def _save_user():
            async with AsyncSessionLocal() as save_db:
                await _save_message(
                    db=save_db,
                    conversation_id=conv_id,
                    session_id=session_id,
                    role=MessageRole.USER,
                    content=message,
                )

        _spawn(_save_user())

    # Send start event
    if not await _ws_send(
        websocket,
        {
            "type": "start",
            "conversation_id": str(conv_id),
            "agent_type": None,
        },
    ):
        return

    # Stream from orchestrator
    full_response = ""
    agent_type_str = "general"
    sources = []
    message_id = uuid.uuid4()

    try:
        if stream:
            async for event in orchestrator_client.send_task_streaming(
                message=message,
                session_id=str(session_id),
                conversation_id=str(conv_id),
                language=language,
            ):
                event_type = event.get("event", event.get("type", ""))
                data = event.get("data", event)
                if event_type == "content":
                    chunk_text = data.get("text", "")
                    full_response += chunk_text
                    if not await _ws_send(
                        websocket,
                        {
                            "type": "content",
                            "content": chunk_text,
                        },
                    ):
                        return
                elif event_type == "agent_type":
                    agent_type_str = data.get("agent", data.get("agentType", "general"))
                elif event_type == "sources":
                    sources = data.get("sources", [])
                elif event_type == "final":
                    full_response = data.get("response", full_response)
                    sources = data.get("sources", sources)
                    agent_type_str = data.get("agent", data.get("agentType", agent_type_str))
                elif event_type == "status":
                    # SSE status event from orchestrator — extract metadata on completion
                    status_state = data.get("status", {}).get("state", "")
                    if status_state == "completed":
                        # Extract full_response from artifacts if we missed streaming deltas
                        if not full_response:
                            artifacts = data.get("artifacts", [])
                            for a in artifacts:
                                if a.get("type") == "text" and a.get("content"):
                                    full_response = a["content"]
                            # Send full text only if no streaming content was received
                            if full_response and not await _ws_send(
                                websocket,
                                {
                                    "type": "content",
                                    "content": full_response,
                                },
                            ):
                                return
                        msg_metadata = (
                            data.get("status", {}).get("message", {}).get("metadata", {})
                            if data.get("status", {}).get("message")
                            else {}
                        )
                        agent_type_str = msg_metadata.get("agent", agent_type_str)
                elif event_type == "done":
                    pass  # Final event, will fall through to end
        else:
            result = await orchestrator_client.send_task(
                message=message,
                session_id=str(session_id),
                conversation_id=str(conv_id),
                language=language,
            )
            rpc_result = result.get("result", {})
            artifacts = rpc_result.get("artifacts", [])
            full_response = ""
            for a in artifacts:
                if a.get("type") == "text":
                    full_response += a.get("content", "")
            msg_metadata = (
                rpc_result.get("status", {}).get("message", {}).get("metadata", {})
                if rpc_result.get("status", {}).get("message")
                else {}
            )
            agent_type_str = msg_metadata.get("agent", "general")
            sources = rpc_result.get("metadata", {}).get("sources", [])

            await _ws_send(
                websocket,
                {
                    "type": "content",
                    "content": full_response,
                },
            )

    except Exception as e:
        logger.error(
            "orchestrator_stream_failed",
            error_type=type(e).__name__,
            error=str(e),
        )
        await _ws_send(
            websocket,
            {
                "type": "error",
                "error": f"Orchestrator failed: {type(e).__name__}: {e!s}",
            },
        )
        return

    latency_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)

    # Save assistant message (async, non-blocking)
    async def _save_assistant():
        async with AsyncSessionLocal() as db:
            try:
                agent_type = AgentType(agent_type_str)
            except ValueError:
                agent_type = AgentType.GENERAL
            await _save_message(
                db=db,
                conversation_id=conv_id,
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=full_response,
                agent_type=agent_type,
                sources=sources,
                latency_ms=latency_ms,
            )

    _spawn(_save_assistant())

    # TTS is handled by frontend useAutoTts hook — no backend TTS call needed
    # Frontend synthesizes audio on first content chunk for lower latency

    # Sources
    if sources:
        await _ws_send(
            websocket,
            {
                "type": "sources",
                "sources": sources,
            },
        )

    # End
    await _ws_send(
        websocket,
        {
            "type": "end",
            "message_id": str(message_id),
            "conversation_id": str(conv_id),
            "agent_type": agent_type_str,
            "latency_ms": latency_ms,
        },
    )
