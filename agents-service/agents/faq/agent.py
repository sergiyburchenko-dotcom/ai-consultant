"""FAQ agent."""
from agents.specialist_base import SpecialistAgent
from agents.faq.system_prompt import FAQ_SYSTEM_PROMPT
from agents.faq.card import FAQ_CARD

faq_agent = SpecialistAgent(
    name="faq_agent",
    description=FAQ_CARD.description,
    instruction=FAQ_SYSTEM_PROMPT,
    version="1.0.0",
)
faq_agent.DOMAIN = "faq"
faq_agent.KNOWLEDGE_COLLECTION = "kb_faq"
