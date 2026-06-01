"""Test specialist agents."""
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_faq_agent_creation():
    from agents.faq.agent import faq_agent
    assert faq_agent.name == "faq_agent"
    assert faq_agent.DOMAIN == "faq"
    assert "faq" in faq_agent.instruction.lower() or "FAQ" in faq_agent.instruction


@pytest.mark.asyncio
async def test_admission_agent_creation():
    from agents.admission.agent import admission_agent
    assert admission_agent.name == "admission_agent"
    assert admission_agent.DOMAIN == "admission"


@pytest.mark.asyncio
async def test_faculty_agent_creation():
    from agents.faculty.agent import faculty_agent
    assert faculty_agent.name == "faculty_agent"
    assert faculty_agent.DOMAIN == "faculty"


@pytest.mark.asyncio
async def test_career_agent_creation():
    from agents.career.agent import career_agent
    assert career_agent.name == "career_agent"
    assert career_agent.DOMAIN == "career"


@pytest.mark.asyncio
async def test_documents_agent_creation():
    from agents.documents.agent import documents_agent
    assert documents_agent.name == "documents_agent"
    assert documents_agent.DOMAIN == "documents"


@pytest.mark.asyncio
async def test_all_agents_have_tools():
    from agents.faq.agent import faq_agent
    from agents.admission.agent import admission_agent
    from agents.faculty.agent import faculty_agent
    from agents.career.agent import career_agent
    from agents.documents.agent import documents_agent

    for agent in [faq_agent, admission_agent, faculty_agent, career_agent, documents_agent]:
        # Each should have at least 3 common tools
        assert len(agent.tools.list_names()) >= 3
        assert "search_knowledge_base" in agent.tools.list_names()
        assert "create_ticket" in agent.tools.list_names()


@pytest.mark.asyncio
async def test_orchestrator_has_routing_tools():
    from agents.orchestrator.agent import orchestrator_agent

    assert "route_to_agent" in orchestrator_agent.tools.list_names()
    assert "list_agents" in orchestrator_agent.tools.list_names()
    assert "escalate_to_human" in orchestrator_agent.tools.list_names()
