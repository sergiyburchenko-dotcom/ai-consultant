"""Orchestrator agent card."""
from shared.a2a.agent_card import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
)

ORCHESTRATOR_CARD = AgentCard(
    name="AI Consultant Orchestrator",
    description=(
        "Головний оркестратор AI-консультанта. Маршрутизує питання абітурієнтів "
        "до спеціалізованих агентів (FAQ, Admission, Faculty, Career, Documents). "
        "Використовує A2A протокол для координації."
    ),
    version="1.0.0",
    url="http://orchestrator:8000",
    provider={"organization": "University AI Lab"},
    capabilities=AgentCapabilities(
        streaming=True,
        push_notifications=False,
        state_transition_history=True,
        multi_turn=True,
    ),
    skills=[
        AgentSkill(
            id="route_to_agent",
            name="Route to Specialist Agent",
            description="Визначає тему питання та маршрутизує до відповідного спеціалізованого агента",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Скільки коштує навчання?",
                "Які документи потрібні для вступу?",
                "Яка зарплата випускників IT?",
            ],
            tags=["routing", "orchestration", "multi-agent"],
        ),
        AgentSkill(
            id="answer_general",
            name="Answer General Questions",
            description="Відповідає на загальні питання про університет (через FAQ agent)",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Де знаходиться університет?",
                "Який контакт приймальної комісії?",
            ],
            tags=["faq", "general"],
        ),
    ],
    default_input_modes=["text"],
    default_output_modes=["text"],
    metadata={"agent_type": "orchestrator", "version": "1.0"},
)
