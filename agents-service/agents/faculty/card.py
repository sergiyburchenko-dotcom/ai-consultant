"""Faculty agent card."""
from shared.a2a.agent_card import AgentCapabilities, AgentCard, AgentSkill

FACULTY_CARD = AgentCard(
    name="Faculty Agent",
    description=(
        "Агент з питань факультетів, спеціальностей та освітніх програм. "
        "Надає інформацію про кафедри, викладачів, навчальні плани."
    ),
    version="1.0.0",
    url="http://faculty-agent:8103",
    provider={"organization": "University AI Lab"},
    capabilities=AgentCapabilities(
        streaming=True,
        push_notifications=False,
        state_transition_history=True,
        multi_turn=True,
    ),
    skills=[
        AgentSkill(
            id="list_faculties",
            name="List Faculties",
            description="Список факультетів та інститутів університету",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Які є факультети?",
                "Скільки факультетів в університеті?",
            ],
            tags=["faculty", "list"],
        ),
        AgentSkill(
            id="specialty_details",
            name="Specialty Details",
            description="Деталі спеціальності: код, назва, предмети, кар'єра",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Розкажи про спеціальність 121",
                "Що вивчають на IT-спеціальності?",
            ],
            tags=["specialty", "program", "curriculum"],
        ),
        AgentSkill(
            id="department_info",
            name="Department Information",
            description="Інформація про кафедри, завідувачів, викладачів",
            input_modes=["text"],
            output_modes=["text"],
            examples=[
                "Хто завідує кафедрою права?",
                "Скільки викладачів на факультеті?",
            ],
            tags=["department", "staff", "professors"],
        ),
    ],
    default_input_modes=["text"],
    default_output_modes=["text"],
    metadata={"agent_type": "specialist", "domain": "faculty"},
)
