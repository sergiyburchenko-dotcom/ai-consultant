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
        description="Загальні питання про університет, студентське життя, правила, контакти",
        keywords=[
            "університет", "вартість", "ціна", "гуртожиток", "стипендія",
            "коли", "де", "скільки", "чи можна", "чи є",
            "графік", "бібліотека", "спорт", "wi-fi", "житло",
            "правила", "сесія", "залік", "іспит", "відвідування",
            "студентський", "навчання", "семестр", "кредит",
            "одночасно", "два університети", "паралельно",
        ],
        priority=1,
    ),
    AgentEndpoint(
        domain="admission",
        name="Admission Agent",
        url="http://admission-agent:8102",
        description="ВСІ питання про вступ: документи для вступу, дедлайни, ЗНО/НМТ, рейтинг, конкурс",
        keywords=[
            "вступ", "заява", "зно", "нмт", "рейтинг", "конкурс",
            "дедлайн", "термін", "кабінет вступника", "пільги", "квота",
            "олімпіада", "медаліст", "бюджет", "контракт",
            "прохідний бал", "подати документи", "зарахування",
            "переведення", "поновлення", "відрахування",
            "документи для вступу", "які документи потрібні",
            "аспірантура", "магістратура вступ",
        ],
        priority=3,
    ),
    AgentEndpoint(
        domain="faculty",
        name="Faculty Agent",
        url="http://faculty-agent:8103",
        description="Факультети, спеціальності, кафедри, освітні програми",
        keywords=[
            "факультет", "спеціальність", "кафедра", "програма",
            "викладач", "декан", "магістратура", "бакалаврат",
            "освітня програма", "напрям", "дисциплін",
        ],
        priority=2,
    ),
    AgentEndpoint(
        domain="career",
        name="Career Agent",
        url="http://career-agent:8104",
        description="Кар'єра, працевлаштування, стажування, кар'єрні можливості",
        keywords=[
            "кар'єра", "робота", "працевлаштування", "стажування", "вакансія",
            "зарплата", "компанія", "резюме", "співбесіда",
            "випускник", "ментор", "нетворкінг",
        ],
        priority=2,
    ),
    AgentEndpoint(
        domain="documents",
        name="Documents Agent",
        url="http://documents-agent:8105",
        description="Отримання/підготовка/переклад документів (НЕ документи для вступу!)",
        keywords=[
            "отримати довідку", "довідка", "дублікат", "нострифікація",
            "апостиль", "переклад документа", "нотаріус",
            "академічна довідка", "витяг", "копія документа",
            "оформити документ", "відновити документ",
        ],
        priority=2,
    ),
]
