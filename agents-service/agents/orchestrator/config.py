"""Orchestrator configuration."""
from dataclasses import dataclass
from typing import List


@dataclass
class AgentEndpoint:
    """Specialist agent endpoint."""

    domain: str
    name: str
    url: str
    description: str
    keywords: List[str]
    priority: int = 1  # higher = more preferred when ambiguous


ORCHESTRATOR_CONFIG = {
    "name": "AI Consultant Orchestrator",
    "description": "Головний оркестратор AI-консультанта. Маршрутизує питання до спеціалізованих агентів.",
    "version": "1.0.0",
    "host": "0.0.0.0",
    "port": 8000,
    "log_level": "INFO",
}

SPECIALIST_AGENTS: List[AgentEndpoint] = [
    AgentEndpoint(
        domain="faq",
        name="FAQ Agent",
        url="http://faq-agent:8101",
        description="Загальні питання про університет, факультети, вартість навчання, гуртожитки",
        keywords=[
            "університет", "вартість", "ціна", "гуртожиток", "стипендія",
            "вступ", "коли", "де", "як", "що", "чи", "скільки",
            "університет", "загальні", "інформація", "контакт", "адреса",
        ],
        priority=1,
    ),
    AgentEndpoint(
        domain="admission",
        name="Admission Agent",
        url="http://admission-agent:8102",
        description="Питання вступу: дедлайни, документи, ЗНО/НМТ, рейтинг, конкурс",
        keywords=[
            "вступ", "заява", "документи", "зно", "нмт", "рейтинг", "конкурс",
            "дедлайн", "термін", "коли подавати", "реєстрація", "кабінет",
            "пільги", "квота", "олімпіада", "золот", "медаліст",
        ],
        priority=2,
    ),
    AgentEndpoint(
        domain="faculty",
        name="Faculty Agent",
        url="http://faculty-agent:8103",
        description="Факультети, спеціальності, кафедри, освітні програми, викладачі",
        keywords=[
            "факультет", "спеціальність", "кафедра", "програма", "курс",
            "викладач", "декан", "магістратура", "бакалаврат", " phd",
            "освітня програма", "напрям", " дисциплін",
        ],
        priority=2,
    ),
    AgentEndpoint(
        domain="career",
        name="Career Agent",
        url="http://career-agent:8104",
        description="Кар'єра, працевлаштування, стажування, кар'єрні можливості випускників",
        keywords=[
            "кар'єра", "робота", "працевлаштування", "стажування", "вакансія",
            "зарплата", "компанія", "фірма", " кар'єрний", "резюме",
            "інтернатура", "практика", "диплом", "випускник",
        ],
        priority=2,
    ),
    AgentEndpoint(
        domain="documents",
        name="Documents Agent",
        url="http://documents-agent:8105",
        description="Необхідні документи для вступу, закордонний паспорт, апостиль",
        keywords=[
            "документ", "паспорт", "апостиль", "переклад", "нотаріус",
            "довідка", "сертифікат", "копія", "оригінал", "заява",
            "реєстрація", "ідентифікаційн", "код",
        ],
        priority=2,
    ),
]
