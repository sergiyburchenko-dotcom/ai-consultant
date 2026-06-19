"""Base ADK agent (LlmAgent)."""
import json
import re
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional

from shared.a2a.message import A2AMessage, Role
from shared.a2a.task import Task, TaskState, TaskStatus, Artifact
from shared.llm_client import llm_client
from shared.logging import get_logger
from shared.config import settings
from agents.base.tools import Tool, ToolRegistry

logger = get_logger(__name__)


@dataclass
class AgentContext:
    """Execution context for an agent run."""

    session_id: str
    user_id: Optional[str] = None
    conversation_history: List[A2AMessage] = field(default_factory=list)
    variables: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        return self.variables.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.variables[key] = value


class BaseAgent(ABC):
    """Abstract base agent."""

    def __init__(
        self,
        name: str,
        description: str,
        version: str = "1.0.0",
    ):
        self.name = name
        self.description = description
        self.version = version
        self.tools = ToolRegistry()
        self.sub_agents: List[BaseAgent] = []

    def add_sub_agent(self, agent: "BaseAgent") -> None:
        self.sub_agents.append(agent)

    @abstractmethod
    async def run(
        self,
        message: A2AMessage,
        context: AgentContext,
    ) -> A2AMessage:
        """Process message and return response."""
        raise NotImplementedError

    @abstractmethod
    async def stream(
        self,
        message: A2AMessage,
        context: AgentContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream response chunks."""
        raise NotImplementedError


class LlmAgent(BaseAgent):
    """
    LLM-powered agent (Google ADK-style).

    Pipeline:
    1. Build prompt: system_instruction + history + user message + tool schemas
    2. Call LLM
    3. Parse tool calls (if any) and execute
    4. Loop until final answer or max iterations
    5. Return A2A message
    """

    def __init__(
        self,
        name: str,
        description: str,
        instruction: str,
        version: str = "1.0.0",
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        max_iterations: int = 5,
    ):
        super().__init__(name, description, version)
        self.instruction = instruction
        self.model = model or settings.LLM_MODEL
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_iterations = max_iterations

    def _build_messages(
        self,
        user_message: A2AMessage,
        context: AgentContext,
        tool_results: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, str]]:
        """Build OpenAI-format messages list."""
        messages = [{"role": "system", "content": self.instruction}]

        # Conversation history
        for msg in context.conversation_history[-settings.MAX_HISTORY_MESSAGES:]:
            content = msg.text_content()
            if not content:
                continue
            role = "user" if msg.role == Role.USER else "assistant"
            messages.append({"role": role, "content": content})

        # Current user message
        messages.append({
            "role": "user",
            "content": user_message.text_content(),
        })

        # Tool results (if any from previous tool calls)
        if tool_results:
            for tr in tool_results:
                messages.append({
                    "role": "tool",
                    "content": json.dumps(tr.get("result", ""), ensure_ascii=False),
                    "tool_call_id": tr.get("call_id", ""),
                })

        return messages

    async def run(
        self,
        message: A2AMessage,
        context: AgentContext,
    ) -> A2AMessage:
        """Run agent to completion."""
        full_response = ""
        tool_results = []

        for iteration in range(self.max_iterations):
            messages = self._build_messages(message, context, tool_results)
            tool_schemas = self.tools.to_openai_schemas() if self.tools.list_names() else None

            kwargs = {}
            if tool_schemas:
                kwargs["tools"] = tool_schemas
                kwargs["tool_choice"] = "auto"

            response = await llm_client.chat(
                messages=messages,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                **kwargs,
            )

            choice = response["choices"][0]
            msg = choice["message"]
            content = msg.get("content", "") or ""
            tool_calls = msg.get("tool_calls", []) or []

            if not tool_calls:
                # Final response
                full_response = content
                break

            # Execute tool calls
            tool_results = []
            for tc in tool_calls:
                fn = tc.get("function", {})
                tool_name = fn.get("name", "")
                try:
                    args = json.loads(fn.get("arguments", "{}"))
                except json.JSONDecodeError:
                    args = {}

                logger.info("tool_call", agent=self.name, tool=tool_name, args=args)
                try:
                    result = await self.tools.execute(tool_name, **args)
                except Exception as e:
                    result = {"error": str(e)}

                tool_results.append({
                    "call_id": tc.get("id", ""),
                    "result": result,
                })
        else:
            # Max iterations reached
            if not full_response:
                full_response = (
                    "Вибачте, я не зміг знайти відповідь. Спробуйте переформулювати."
                )

        return A2AMessage.agent_text(full_response, metadata={
            "agent": self.name,
            "iterations": iteration + 1,
        })

    async def stream(
        self,
        message: A2AMessage,
        context: AgentContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream response with tool-calling support."""
        tool_results = []

        for iteration in range(self.max_iterations):
            messages = self._build_messages(message, context, tool_results)
            tool_schemas = self.tools.to_openai_schemas() if self.tools.list_names() else None

            kwargs = {}
            if tool_schemas:
                kwargs["tools"] = tool_schemas
                kwargs["tool_choice"] = "auto"

            # Stream the LLM call
            buffer = ""
            tool_calls_data = []
            current_tool_call = None

            async for chunk in llm_client.chat_stream(
                messages=messages,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                **kwargs,
            ):
                if not chunk.get("choices"):
                    continue
                choice = chunk["choices"][0]
                delta = choice.get("delta", {})

                # Content tokens
                content = delta.get("content", "")
                if content:
                    buffer += content
                    yield {
                        "type": "content",
                        "delta": content,
                        "accumulated": buffer,
                    }

                # Tool call deltas
                tc_delta = delta.get("tool_calls")
                if tc_delta:
                    for tc in tc_delta:
                        tc_index = tc.get("index", 0)
                        # Ensure we have enough slots
                        while len(tool_calls_data) <= tc_index:
                            tool_calls_data.append({"id": "", "function": {"name": "", "arguments": ""}})
                        current = tool_calls_data[tc_index]

                        if tc.get("id"):
                            current["id"] = tc["id"]
                        fn = tc.get("function", {})
                        if fn.get("name"):
                            current["function"]["name"] = fn["name"]
                        if fn.get("arguments"):
                            current["function"]["arguments"] += fn["arguments"]

            # Check if there are tool calls to execute
            if tool_calls_data and any(tc["function"]["name"] for tc in tool_calls_data):
                # Execute tool calls
                tool_results = []
                for tc in tool_calls_data:
                    tool_name = tc["function"]["name"]
                    try:
                        args = json.loads(tc["function"]["arguments"] or "{}")
                    except json.JSONDecodeError:
                        args = {}

                    logger.info("tool_call", agent=self.name, tool=tool_name, args=args)
                    try:
                        result = await self.tools.execute(tool_name, **args)
                    except Exception as e:
                        result = {"error": str(e)}

                    tool_results.append({
                        "call_id": tc.get("id", ""),
                        "result": result,
                    })

                # Continue loop — next iteration will stream the response with tool results
                continue

            # No tool calls — this is the final response
            yield {
                "type": "done",
                "final": buffer,
                "agent": self.name,
            }
            return

        # Max iterations reached
        if not buffer:
            yield {
                "type": "content",
                "delta": "Вибачте, я не зміг знайти відповідь. Спробуйте переформулювати.",
                "accumulated": "Вибачте, я не зміг знайти відповідь. Спробуйте переформулювати.",
            }
        yield {
            "type": "done",
            "final": buffer or "Вибачте, я не зміг знайти відповідь. Спробуйте переформулювати.",
            "agent": self.name,
        }
