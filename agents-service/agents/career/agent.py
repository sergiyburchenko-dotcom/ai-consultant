"""Career agent."""
from agents.specialist_base import SpecialistAgent
from agents.career.system_prompt import CAREER_SYSTEM_PROMPT
from agents.career.card import CAREER_CARD

career_agent = SpecialistAgent(
    name="career_agent",
    description=CAREER_CARD.description,
    instruction=CAREER_SYSTEM_PROMPT,
    version="1.0.0",
)
career_agent.DOMAIN = "career"
career_agent.KNOWLEDGE_COLLECTION = "kb_career"
