"""Documents agent card."""
from shared.a2a.agent_card import AgentCapabilities, AgentCard, AgentSkill

DOCUMENTS_CARD = AgentCard(
    name="Documents Agent",
    description=(
        "Агент з питань документів. Надає інформацію про перелік документів для вступу, "
        "апостиль, переклад, документи для іноземних громадян."
    ),
    version="1.0.0",
    url="http://documents-agent:8105",
    provider={"organization": "University AI Lab"},
    capabilities=AgentCapabilities(
        streaming=True,
        push_notifications=False,
        state_transition_history=True,
        multi_turn=True,
    ),
    skills=[
        AgentSkill(
            id="document_list",
            name="Required Documents List",
            description="Список необхідних документів для вступу",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Які документи потрібні для вступу?",
                "Що взяти на подачу?",
            ],
            tags=["documents", "list", "requirements"],
        ),
        AgentSkill(
            id="apostille_translation",
            name="Apostille & Translation",
            description="Апостиль, нотаріальний переклад, легалізація документів",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Як зробити апостиль на атестат?",
                "Чи потрібен переклад паспорта?",
            ],
            tags=["apostille", "translation", "legalization"],
        ),
        AgentSkill(
            id="foreign_documents",
            name="Foreign Citizens Documents",
            description="Особливості вступу для іноземних громадян",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Які документи для іноземця?",
                "Чи потрібна віза?",
            ],
            tags=["foreign", "international", "visa"],
        ),
    ],
    default_input_modes=["text"],
    default_output_modes=["text"],
    metadata={"agent_type": "specialist", "domain": "documents"},
)
