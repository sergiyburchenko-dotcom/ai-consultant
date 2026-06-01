"""FAQ agent card."""
from shared.a2a.agent_card import AgentCapabilities, AgentCard, AgentSkill

FAQ_CARD = AgentCard(
    name="FAQ Agent",
    description=(
        "Агент загальних питань. Відповідає на типові питання абітурієнтів про "
        "університет, вартість навчання, гуртожитки, стипендії, контакти."
    ),
    version="1.0.0",
    url="http://faq-agent:8101",
    provider={"organization": "University AI Lab"},
    capabilities=AgentCapabilities(
        streaming=True,
        push_notifications=False,
        state_transition_history=True,
        multi_turn=True,
    ),
    skills=[
        AgentSkill(
            id="answer_general_faq",
            name="Answer General FAQ",
            description="Відповідає на загальні питання про університет",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Скільки коштує навчання на бакалавраті?",
                "Чи є гуртожиток?",
                "Які стипендії доступні?",
                "Де знаходиться університет?",
            ],
            tags=["faq", "general", "university-info"],
        ),
        AgentSkill(
            id="cost_info",
            name="Tuition & Cost Information",
            description="Надає інформацію про вартість навчання, гуртожитку, інших послуг",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Скільки коштує семестр?",
                "Чи є знижки для відмінників?",
            ],
            tags=["tuition", "cost", "pricing"],
        ),
    ],
    default_input_modes=["text"],
    default_output_modes=["text"],
    metadata={"agent_type": "specialist", "domain": "faq"},
)
