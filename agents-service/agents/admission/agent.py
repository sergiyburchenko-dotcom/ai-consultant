"""Admission agent."""
from agents.admission.card import ADMISSION_CARD
from agents.admission.system_prompt import ADMISSION_SYSTEM_PROMPT
from agents.specialist_base import SpecialistAgent

admission_agent = SpecialistAgent(
    name="admission_agent",
    description=ADMISSION_CARD.description,
    instruction=ADMISSION_SYSTEM_PROMPT,
    version="1.0.0",
)
admission_agent.DOMAIN = "admission"
admission_agent.KNOWLEDGE_COLLECTION = "kb_admission"
