"""Admission agent card."""
from shared.a2a.agent_card import AgentCapabilities, AgentCard, AgentSkill

ADMISSION_CARD = AgentCard(
    name="Admission Agent",
    description=(
        "Агент з питань вступу. Надає інформацію про дедлайни, прохідні бали, "
        "ЗНО/НМТ, рейтингові списки, квоти та пільги."
    ),
    version="1.0.0",
    url="http://admission-agent:8102",
    provider={"organization": "University AI Lab"},
    capabilities=AgentCapabilities(
        streaming=True,
        push_notifications=False,
        state_transition_history=True,
        multi_turn=True,
    ),
    skills=[
        AgentSkill(
            id="admission_deadlines",
            name="Admission Deadlines",
            description="Інформація про терміни подачі документів, дедлайни реєстрації",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Коли початок прийому документів?",
                "Який дедлайн подачі заяв?",
            ],
            tags=["admission", "deadlines", "timeline"],
        ),
        AgentSkill(
            id="entrance_exams",
            name="Entrance Exams (ЗНО/НМТ)",
            description="Інформація про необхідні іспити, мінімальні бали, предмети",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Які ЗНО потрібні для юридичного?",
                "Мінімальний бал з математики?",
            ],
            tags=["zno", "nmt", "exams"],
        ),
        AgentSkill(
            id="rating_competition",
            name="Rating & Competition",
            description="Прохідні бали, конкурс, рейтингові списки минулих років",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Який прохідний бал на комп'ютерні науки?",
                "Скільки місць на спеціальності?",
            ],
            tags=["rating", "competition", "passing-score"],
        ),
    ],
    default_input_modes=["text"],
    default_output_modes=["text"],
    metadata={"agent_type": "specialist", "domain": "admission"},
)
