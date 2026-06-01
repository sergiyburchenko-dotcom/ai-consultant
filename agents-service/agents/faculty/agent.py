"""Faculty agent."""
from agents.specialist_base import SpecialistAgent
from agents.faculty.system_prompt import FACULTY_SYSTEM_PROMPT
from agents.faculty.card import FACULTY_CARD

faculty_agent = SpecialistAgent(
    name="faculty_agent",
    description=FACULTY_CARD.description,
    instruction=FACULTY_SYSTEM_PROMPT,
    version="1.0.0",
)
faculty_agent.DOMAIN = "faculty"
faculty_agent.KNOWLEDGE_COLLECTION = "kb_faculty"
