"""Shared base for specialist agents."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from agents.base.agent import AgentContext, LlmAgent
from agents.base.tools import tool
from shared.a2a.message import A2AMessage
from shared.config import settings
from shared.logging import get_logger
from shared.rag_client import rag_client

logger = get_logger(__name__)


class SpecialistAgent(LlmAgent):
    """
    Base class for specialist agents.

    Each specialist:
    - Has a domain-specific system prompt
    - Uses RAG over its knowledge base
    - Has domain-specific tools (create_ticket, get_university_info, etc.)
    - Exposes A2A protocol
    """

    DOMAIN: str = "default"
    KNOWLEDGE_COLLECTION: str = "kb_default"

    def __init__(
        self,
        name: str,
        description: str,
        instruction: str,
        version: str = "1.0.0",
        **kwargs,
    ):
        super().__init__(
            name=name,
            description=description,
            instruction=instruction,
            version=version,
            **kwargs,
        )
        self._register_common_tools()

    @property
    def rag(self):
        """RAG client for this agent's domain.

        Lazy: DOMAIN is assigned post-construction in agents/<d>/agent.py,
        so binding at __init__ time would stick to kb_default (P2-S1).
        """
        return rag_client.get(self.DOMAIN)

    def _register_common_tools(self):
        """Register tools common to all specialist agents."""

        @tool(
            name="search_knowledge_base",
            description=f"Search the {self.DOMAIN} knowledge base for relevant information.",
        )
        async def search_knowledge_base(query: str, top_k: int = 5) -> list:
            """Search KB for relevant documents.

            Args:
                query: search query
                top_k: number of results to return
            """
            results = await self.rag.query(query, top_k=top_k)
            return [
                {
                    "text": r["text"],
                    "score": r["score"],
                    "metadata": r["metadata"],
                }
                for r in results
            ]

        @tool(
            name="create_ticket",
            description="Create a support ticket for the user (e.g., for follow-up by human operator).",
        )
        async def create_ticket(
            question: str,
            user_email: str | None = None,
            priority: str = "normal",
        ) -> dict:
            """Create support ticket.

            Args:
                question: user's question
                user_email: contact email
                priority: low | normal | high | urgent
            """
            try:
                from shared.http_client import HTTPClient
                client = HTTPClient(base_url=settings.BACKEND_URL)
                payload = {
                    "question": question,
                    "user_email": user_email,
                    "priority": priority,
                    "source": f"agent:{self.DOMAIN}",
                }
                r = await client.post("/api/v1/tickets/", json=payload)
                await client.close()
                return {"success": True, "ticket": r}
            except Exception as e:
                return {"success": False, "error": str(e)}

        @tool(
            name="get_university_info",
            description="Get general university information (name, address, contacts).",
        )
        async def get_university_info() -> dict:
            """Get university info (first university in DB)."""
            try:
                from shared.http_client import HTTPClient
                client = HTTPClient(base_url=settings.BACKEND_URL)
                # NOTE: backend exposes /api/v1/universities/ (plural);
                # there is no /api/v1/university/info (was 404 before).
                r = await client.get("/api/v1/universities/", params={"page_size": 1})
                await client.close()
                items = (r or {}).get("items", [])
                if items:
                    return items[0]
                return {"error": "no universities in DB"}
            except Exception as e:
                return {"error": str(e)}

        self.tools.register(search_knowledge_base)
        self.tools.register(create_ticket)
        self.tools.register(get_university_info)

    async def _build_context_message(self, user_query: str) -> str:
        """Pre-fetch RAG context and prepend to user message.

        top_k=5: list-questions ("які є факультети") need the full
        enumeration chunks, which rarely all fit in top-3 (2026-10-16:
        faculty list lost to program fragments, model confabulated).
        """
        results = await self.rag.query(user_query, top_k=5)
        if not results:
            # No KB context: explicit directive beats prompt rules (P1-S2).
            # Model cannot reliably detect empty RAG on its own and confabulates.
            return (
                f"{user_query}\n\n"
                "[Системне зауваження: база знань НЕ містить інформації за цим запитом. "
                "Чесно повідом користувача, що точної інформації немає, НЕ вигадуй факти, "
                "списки, дати чи числа, і запропонуй звернутись до приймальної комісії "
                "або створити тікет.]"
            )

        context_text = "\n\n".join([
            f"[Документ {i+1} (релевантність: {r['score']:.2f})]\n{r['text']}"
            for i, r in enumerate(results)
        ])

        return (
            f"Контекст з бази знань:\n{context_text}\n\n"
            f"Питання користувача: {user_query}"
        )

    async def run(
        self,
        message: A2AMessage,
        context: AgentContext,
    ) -> A2AMessage:
        """Run agent with RAG context injection."""
        user_text = message.text_content()

        # Pre-fetch RAG context
        augmented = await self._build_context_message(user_text)

        # Build a new message with augmented content
        augmented_message = A2AMessage.user_text(
            augmented,
            metadata=message.metadata,
        )

        # Delegate to LlmAgent
        return await super().run(augmented_message, context)

    async def stream(
        self,
        message: A2AMessage,
        context: AgentContext,
    ):
        """Stream agent with RAG context injection."""
        user_text = message.text_content()

        # Pre-fetch RAG context
        augmented = await self._build_context_message(user_text)

        # Build a new message with augmented content
        augmented_message = A2AMessage.user_text(
            augmented,
            metadata=message.metadata,
        )

        # Delegate to LlmAgent.stream()
        async for chunk in super().stream(augmented_message, context):
            yield chunk
