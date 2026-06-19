"""Orchestrator agent (Google ADK-style with routing)."""
import json
import re
from typing import Any, AsyncGenerator, Dict, List, Optional

from shared.a2a.message import A2AMessage, Role
from shared.a2a.task import Task, TaskState
from shared.config import settings
from shared.llm_client import llm_client
from shared.logging import get_logger
from agents.base.agent import AgentContext, BaseAgent
from agents.base.tools import Tool, tool
from agents.orchestrator.config import SPECIALIST_AGENTS
from agents.orchestrator.coordinator import multi_agent_coordinator
from agents.orchestrator.router import intent_router
from agents.orchestrator.system_prompt import ORCHESTRATOR_SYSTEM_PROMPT

logger = get_logger(__name__)


class OrchestratorAgent(BaseAgent):
    """
    Top-level orchestrator.

    Pipeline:
    1. Receive user message
    2. Classify intent (keyword + LLM)
    3. Route to specialist agent
    4. Aggregate response
    5. Return final answer

    Tools (for direct LLM use if needed):
    - route_to_agent
    - list_agents
    - create_ticket
    """

    def __init__(self, **kwargs):
        super().__init__(
            name=kwargs.get("name", "orchestrator"),
            description=kwargs.get("description", "AI Consultant Orchestrator"),
            version=kwargs.get("version", "1.0.0"),
        )
        self.instruction = ORCHESTRATOR_SYSTEM_PROMPT

        # Register tools
        self._register_tools()

    def _register_tools(self):
        """Register orchestrator tools."""

        @tool(
            name="route_to_agent",
            description="Route a user query to a specialist agent by domain. Returns the agent's response.",
        )
        async def route_to_agent(query: str, domain: str) -> Dict[str, Any]:
            """Route query to specialist agent.

            Args:
                query: user question text
                domain: target agent domain (faq, admission, faculty, career, documents)
            """
            agent = next((a for a in SPECIALIST_AGENTS if a.domain == domain), None)
            if not agent:
                return {"error": f"Unknown agent domain: {domain}"}

            result = await multi_agent_coordinator.call_agent(agent, query)
            return result

        @tool(
            name="list_agents",
            description="List all available specialist agents with their capabilities.",
        )
        async def list_agents() -> List[Dict[str, str]]:
            """List specialist agents."""
            return [
                {
                    "domain": a.domain,
                    "name": a.name,
                    "description": a.description,
                }
                for a in SPECIALIST_AGENTS
            ]

        @tool(
            name="escalate_to_human",
            description="Escalate complex query to a human operator (creates a support ticket).",
        )
        async def escalate_to_human(
            question: str,
            user_email: Optional[str] = None,
            context: Optional[str] = None,
        ) -> Dict[str, Any]:
            """Create support ticket for human handoff."""
            try:
                from shared.http_client import HTTPClient
                client = HTTPClient(base_url=settings.BACKEND_URL)
                payload = {
                    "question": question,
                    "user_email": user_email,
                    "context": context,
                    "source": "orchestrator",
                    "priority": "normal",
                }
                r = await client.post("/api/v1/tickets/", json=payload)
                await client.close()
                return {"success": True, "ticket": r}
            except Exception as e:
                return {"success": False, "error": str(e)}

        self.tools.register(route_to_agent)
        self.tools.register(list_agents)
        self.tools.register(escalate_to_human)

    async def run(
        self,
        message: A2AMessage,
        context: AgentContext,
    ) -> A2AMessage:
        """Process user message end-to-end."""
        user_text = message.text_content()
        session_id = context.session_id

        logger.info("orchestrator_received", session_id=session_id, query_length=len(user_text))

        # 1. Classify intent
        agent, confidence, reasoning = await intent_router.route(user_text)
        logger.info(
            "intent_routed",
            agent=agent.domain,
            confidence=confidence,
            reasoning=reasoning,
        )

        # Store routing decision in context
        context.set("selected_agent", agent.domain)
        context.set("routing_confidence", confidence)
        context.set("routing_reasoning", reasoning)

        # 2. Call specialist agent
        if confidence < 0.4:
            # Low confidence — try FAQ as fallback
            agent = next(a for a in SPECIALIST_AGENTS if a.domain == "faq")

        result = await multi_agent_coordinator.call_agent(agent, user_text, session_id)

        # 3. Build response
        if result.get("success"):
            text = result.get("text", "")
            response_text = text or "Вибачте, я не зміг знайти відповідь."
        else:
            error_msg = result.get("error", "Unknown error")
            response_text = (
                f"Вибачте, сталася помилка при обробці вашого питання. "
                f"Спробуйте переформулювати або зверніться до підтримки.\n\n"
                f"Технічна інформація: {error_msg}"
            )

        return A2AMessage.agent_text(
            response_text,
            metadata={
                "agent": agent.domain,
                "confidence": confidence,
                "reasoning": reasoning,
                "task_id": result.get("task_id"),
                "elapsed": result.get("elapsed"),
            },
        )

    async def stream(
        self,
        message: A2AMessage,
        context: AgentContext,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream response with true token-level streaming from specialist."""
        user_text = message.text_content()
        session_id = context.session_id

        logger.info("orchestrator_stream_start", session_id=session_id, query_length=len(user_text))

        yield {"type": "status", "state": "analyzing", "message": "Аналізую питання..."}

        # 1. Route intent
        agent, confidence, reasoning = await intent_router.route(user_text)

        logger.info(
            "intent_routed_stream",
            agent=agent.domain,
            confidence=confidence,
            reasoning=reasoning,
        )

        yield {
            "type": "routing",
            "agent": agent.domain,
            "confidence": confidence,
            "reasoning": reasoning,
        }

        if confidence < 0.4:
            agent = next(a for a in SPECIALIST_AGENTS if a.domain == "faq")

        yield {
            "type": "status",
            "state": "calling_agent",
            "message": f"Звертаюсь до {agent.name}...",
        }

        # 2. Stream from specialist via A2A tasks/sendSubscribe
        accumulated = ""
        agent_name = agent.domain
        try:
            async for chunk in multi_agent_coordinator.call_agent_streaming(
                agent, user_text, session_id
            ):
                if chunk["type"] == "content":
                    accumulated = chunk.get("accumulated", accumulated + chunk.get("text", ""))
                    yield {
                        "type": "content",
                        "delta": chunk.get("text", ""),
                        "accumulated": accumulated,
                    }
                elif chunk["type"] == "final":
                    accumulated = chunk.get("text", accumulated)
                    agent_name = chunk.get("agent", agent.domain)
                elif chunk["type"] == "done":
                    break
        except Exception as e:
            logger.error("stream_specialist_failed", error=str(e), agent=agent.domain)
            accumulated = (
                f"Вибачте, сталася помилка при зверненні до {agent.name}. "
                f"Спробуйте переформулювати."
            )
            yield {
                "type": "content",
                "delta": accumulated,
                "accumulated": accumulated,
            }

        yield {
            "type": "done",
            "agent": agent_name,
        }


orchestrator_agent = OrchestratorAgent(
    name="orchestrator",
    description="AI Consultant Orchestrator",
    version="1.0.0",
)
