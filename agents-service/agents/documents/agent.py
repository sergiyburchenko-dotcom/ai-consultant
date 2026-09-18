"""Documents agent."""
from agents.documents.card import DOCUMENTS_CARD
from agents.documents.system_prompt import DOCUMENTS_SYSTEM_PROMPT
from agents.specialist_base import SpecialistAgent

documents_agent = SpecialistAgent(
    name="documents_agent",
    description=DOCUMENTS_CARD.description,
    instruction=DOCUMENTS_SYSTEM_PROMPT,
    version="1.0.0",
)
documents_agent.DOMAIN = "documents"
documents_agent.KNOWLEDGE_COLLECTION = "kb_documents"
