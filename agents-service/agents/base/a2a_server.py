"""A2A server (FastAPI app exposing A2A protocol endpoints)."""
import asyncio
import json
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Dict, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel

from shared.a2a.agent_card import AgentCard
from shared.a2a.jsonrpc import (
    JSONRPCErrorCode,
    JSONRPCRequest,
    JSONRPCResponse,
)
from shared.a2a.message import A2AMessage
from shared.a2a.task import Task, TaskState
from shared.config import settings
from shared.logging import configure_logging, get_logger
from agents.base.agent import AgentContext, BaseAgent
from agents.base.task_manager import TaskManager

logger = get_logger(__name__)


class A2AServer:
    """
    A2A server exposing agent via JSON-RPC 2.0 + Agent Card.

    Endpoints:
    - GET  /.well-known/agent.json        — Agent Card
    - POST /a2a/json-rpc                  — JSON-RPC 2.0 (tasks/send, tasks/get, tasks/cancel)
    - GET  /a2a/tasks/{id}/stream         — SSE task streaming
    - GET  /health, /ready, /metrics
    """

    def __init__(
        self,
        agent: BaseAgent,
        card: AgentCard,
        host: str = "0.0.0.0",
        port: int = 8000,
        log_level: str = "INFO",
    ):
        self.agent = agent
        self.card = card
        self.host = host
        self.port = port
        self.log_level = log_level
        self.task_manager = TaskManager(max_concurrent=10)
        self.app = self._build_app()

    def _build_app(self) -> FastAPI:
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            logger.info("a2a_server_starting", agent=self.agent.name, port=self.port)
            yield
            logger.info("a2a_server_stopped", agent=self.agent.name)

        app = FastAPI(
            title=self.agent.name,
            version=self.agent.version,
            lifespan=lifespan,
        )

        # Well-known Agent Card
        @app.get("/.well-known/agent.json", response_model=AgentCard, tags=["discovery"])
        async def agent_card():
            return self.card

        # JSON-RPC 2.0 endpoint
        @app.post("/a2a/json-rpc", tags=["a2a"])
        async def json_rpc(request: Request):
            body = await request.json()
            try:
                rpc = JSONRPCRequest(**body)
            except Exception as e:
                return JSONRPCResponse.failure(
                    id=body.get("id", "unknown"),
                    code=JSONRPCErrorCode.INVALID_REQUEST,
                    message=f"Invalid JSON-RPC request: {e}",
                ).model_dump()

            try:
                if rpc.method == "tasks/send":
                    return await self._handle_send(rpc)
                elif rpc.method == "tasks/sendSubscribe":
                    return await self._handle_send_subscribe(request, rpc)
                elif rpc.method == "tasks/get":
                    return await self._handle_get(rpc)
                elif rpc.method == "tasks/cancel":
                    return await self._handle_cancel(rpc)
                elif rpc.method == "agent/card":
                    return JSONRPCResponse.success(rpc.id, self.card.model_dump()).model_dump()
                else:
                    return JSONRPCResponse.failure(
                        rpc.id,
                        JSONRPCErrorCode.METHOD_NOT_FOUND,
                        f"Method '{rpc.method}' not found",
                    ).model_dump()
            except Exception as e:
                logger.error("jsonrpc_error", method=rpc.method, error=str(e))
                return JSONRPCResponse.failure(
                    rpc.id,
                    JSONRPCErrorCode.INTERNAL_ERROR,
                    f"Internal error: {str(e)}",
                ).model_dump()

        # SSE task streaming
        @app.get("/a2a/tasks/{task_id}/stream", tags=["a2a"])
        async def task_stream(task_id: str):
            return StreamingResponse(
                self._stream_task(task_id),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        # Health
        @app.get("/health")
        async def health():
            return {
                "status": "ok",
                "agent": self.agent.name,
                "version": self.agent.version,
            }

        @app.get("/ready")
        async def ready():
            return {"status": "ready", "agent": self.agent.name}

        @app.get("/metrics")
        async def metrics():
            tasks = self.task_manager.list_tasks()
            agent_name = self.agent.name
            total = len(tasks)
            working = sum(1 for t in tasks if t.status.state == TaskState.WORKING)
            completed = sum(1 for t in tasks if t.status.state == TaskState.COMPLETED)
            failed = sum(1 for t in tasks if t.status.state == TaskState.FAILED)
            lines = [
                f"# HELP a2a_tasks_total Total tasks handled by agent.",
                f"# TYPE a2a_tasks_total counter",
                f'a2a_tasks_total{{agent="{agent_name}"}} {total}',
                f"# HELP a2a_tasks_working Currently working tasks.",
                f"# TYPE a2a_tasks_working gauge",
                f'a2a_tasks_working{{agent="{agent_name}"}} {working}',
                f"# HELP a2a_tasks_completed Completed tasks.",
                f"# TYPE a2a_tasks_completed counter",
                f'a2a_tasks_completed{{agent="{agent_name}"}} {completed}',
                f"# HELP a2a_tasks_failed Failed tasks.",
                f"# TYPE a2a_tasks_failed counter",
                f'a2a_tasks_failed{{agent="{agent_name}"}} {failed}',
                f"# HELP a2a_up Whether the agent is up.",
                f"# TYPE a2a_up gauge",
                f'a2a_up{{agent="{agent_name}"}} 1',
            ]
            return PlainTextResponse("\n".join(lines) + "\n")

        return app

    async def _handle_send(self, rpc: JSONRPCRequest) -> Dict[str, Any]:
        params = rpc.params or {}
        message_data = params.get("message", {})
        session_id = params.get("sessionId")
        task_id = params.get("id")

        # Build A2A message
        try:
            message = A2AMessage(**message_data)
        except Exception as e:
            return JSONRPCResponse.failure(
                rpc.id,
                JSONRPCErrorCode.INVALID_PARAMS,
                f"Invalid message: {e}",
            ).model_dump()

        # Execute task
        context = AgentContext(session_id=session_id or uuid.uuid4().hex)

        async def executor(task: Task) -> A2AMessage:
            response = await self.agent.run(message, context)
            return response

        task = await self.task_manager.send_task(
            message=message,
            session_id=context.session_id,
            task_id=task_id,
            executor=executor,
        )

        # Wait for completion (synchronous mode)
        max_wait = 60
        waited = 0
        while not task.is_terminal() and waited < max_wait:
            await asyncio.sleep(0.1)
            waited += 0.1
            task = self.task_manager.get_task(task.id) or task

        return JSONRPCResponse.success(
            rpc.id,
            self._serialize_task(task),
        ).model_dump()


    async def _handle_send_subscribe(self, request: Request, rpc: JSONRPCRequest):
        """Handle tasks/sendSubscribe — stream tokens via SSE."""
        params = rpc.params or {}
        message_data = params.get("message", {})
        session_id = params.get("sessionId")
        task_id = params.get("id")

        try:
            message = A2AMessage(**message_data)
        except Exception as e:
            return JSONRPCResponse.failure(
                rpc.id,
                JSONRPCErrorCode.INVALID_PARAMS,
                f"Invalid message: {e}",
            ).model_dump()

        context = AgentContext(session_id=session_id or uuid.uuid4().hex)

        async def event_stream():
            q = self.task_manager.subscribe(task_id or "stream")
            try:
                # Mark task as working
                yield f"event: status\ndata: {json.dumps({'status': {'state': 'working'}}, ensure_ascii=False)}\n\n"

                # Stream from agent
                full_response = ""
                agent_name = self.agent.name
                try:
                    async for chunk in self.agent.stream(message, context):
                        chunk_type = chunk.get("type", "")

                        if chunk_type == "content":
                            delta = chunk.get("delta", "")
                            full_response += chunk.get("accumulated", delta)
                            # Emit token-level content event
                            yield f"event: content\ndata: {json.dumps({'text': delta, 'accumulated': full_response}, ensure_ascii=False)}\n\n"

                        elif chunk_type == "done":
                            full_response = chunk.get("final", full_response)
                            agent_name = chunk.get("agent", agent_name)

                except Exception as e:
                    logger.error("stream_agent_error", error=str(e))
                    full_response = f"Помилка: {str(e)}"

                # Emit final response as artifact
                artifact = {
                    "type": "text",
                    "content": full_response,
                }
                status_payload = {
                    "status": {
                        "state": "completed",
                        "message": {
                            "role": "agent",
                            "parts": [{"type": "text", "text": full_response}],
                            "metadata": {"agent": agent_name},
                        },
                    },
                    "artifacts": [artifact],
                }
                yield f"event: status\ndata: {json.dumps(status_payload, ensure_ascii=False)}\n\n"

                # Done
                yield f"event: done\ndata: {json.dumps({'task_id': task_id or 'stream', 'response': full_response}, ensure_ascii=False)}\n\n"

            finally:
                self.task_manager.unsubscribe(task_id or "stream", q)

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def _handle_get(self, rpc: JSONRPCRequest) -> Dict[str, Any]:
        params = rpc.params or {}
        task_id = params.get("id", "")

        task = self.task_manager.get_task(task_id)
        if not task:
            return JSONRPCResponse.failure(
                rpc.id,
                JSONRPCErrorCode.TASK_NOT_FOUND,
                f"Task '{task_id}' not found",
            ).model_dump()

        return JSONRPCResponse.success(
            rpc.id,
            self._serialize_task(task),
        ).model_dump()

    async def _handle_cancel(self, rpc: JSONRPCRequest) -> Dict[str, Any]:
        params = rpc.params or {}
        task_id = params.get("id", "")

        task = await self.task_manager.cancel_task(task_id)
        if not task:
            return JSONRPCResponse.failure(
                rpc.id,
                JSONRPCErrorCode.TASK_NOT_FOUND,
                f"Task '{task_id}' not found",
            ).model_dump()

        return JSONRPCResponse.success(
            rpc.id,
            self._serialize_task(task),
        ).model_dump()

    async def _stream_task(self, task_id: str) -> AsyncGenerator[str, None]:
        """SSE stream of task updates."""
        q = self.task_manager.subscribe(task_id)
        try:
            last_state = None
            while True:
                try:
                    task: Task = await asyncio.wait_for(q.get(), timeout=30.0)
                    if task.status.state != last_state:
                        payload = self._serialize_task(task)
                        yield f"event: status\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                        last_state = task.status.state

                    if task.is_terminal():
                        # Final state — done
                        yield f"event: done\ndata: {json.dumps({'task_id': task_id})}\n\n"
                        break
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            self.task_manager.unsubscribe(task_id, q)

    @staticmethod
    def _serialize_task(task: Task) -> Dict[str, Any]:
        return {
            "id": task.id,
            "sessionId": task.session_id,
            "status": {
                "state": task.status.state.value,
                "message": task.status.message.model_dump() if task.status.message else None,
            },
            "artifacts": [
                {**a.model_dump(), "content": a.content if isinstance(a.content, (str, dict, list)) else str(a.content)}
                for a in task.artifacts
            ],
            "history": [m.model_dump() for m in task.history],
        }

    def run(self):
        """Start the server (blocking)."""
        configure_logging(self.log_level, settings.LOG_FORMAT)
        uvicorn.run(
            self.app,
            host=self.host,
            port=self.port,
            log_level=self.log_level.lower(),
        )
