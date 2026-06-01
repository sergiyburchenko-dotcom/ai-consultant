"""Career agent card."""
from shared.a2a.agent_card import AgentCapabilities, AgentCard, AgentSkill

CAREER_CARD = AgentCard(
    name="Career Agent",
    description=(
        "Агент з кар'єрних питань. Інформація про працевлаштування випускників, "
        "стажування, зарплати, компанії-партнери, кар'єрний центр."
    ),
    version="1.0.0",
    url="http://career-agent:8104",
    provider={"organization": "University AI Lab"},
    capabilities=AgentCapabilities(
        streaming=True,
        push_notifications=False,
        state_transition_history=True,
        multi_turn=True,
    ),
    skills=[
        AgentSkill(
            id="employment_stats",
            name="Employment Statistics",
            description="Статистика працевлаштування випускників за спеціальностями",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Скільки випускників працевлаштовується?",
                "Який відсоток IT-випускників має роботу?",
            ],
            tags=["employment", "statistics"],
        ),
        AgentSkill(
            id="salary_info",
            name="Salary Information",
            description="Середні зарплати по спеціальностях та позиціях",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Яка зарплата junior розробника?",
                "Скільки заробляють юристи?",
            ],
            tags=["salary", "compensation"],
        ),
        AgentSkill(
            id="internships",
            name="Internships & Practice",
            description="Програми стажувань та практики",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Які компанії пропонують стажування?",
                "Чи є практика в Google?",
            ],
            tags=["internship", "practice", "partners"],
        ),
    ],
    default_input_modes=["text"],
    default_output_modes=["text"],
    metadata={"agent_type": "specialist", "domain": "career"},
)
