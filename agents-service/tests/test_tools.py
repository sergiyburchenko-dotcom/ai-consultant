"""Test tool framework."""
import pytest
import pytest_asyncio

from agents.base.tools import Tool, ToolRegistry, tool


@pytest.mark.asyncio
async def test_sync_tool():
    @tool(name="add", description="Add two numbers")
    def add(a: int, b: int) -> int:
        return a + b

    assert add.name == "add"
    assert add.is_async is False
    result = await add.execute(a=2, b=3)
    assert result == 5


@pytest.mark.asyncio
async def test_async_tool():
    @tool(name="fetch", description="Fetch data")
    async def fetch(url: str) -> dict:
        return {"url": url, "data": "ok"}

    assert fetch.is_async is True
    result = await fetch.execute(url="http://test")
    assert result["url"] == "http://test"


def test_tool_schema():
    @tool(name="greet", description="Greet")
    def greet(name: str, formal: bool = False) -> str:
        return f"Hello {name}"

    schema = greet.to_openai_schema()
    assert schema["type"] == "function"
    assert schema["function"]["name"] == "greet"
    assert "name" in schema["function"]["parameters"]["properties"]


def test_tool_registry():
    reg = ToolRegistry()

    @tool(name="t1", description="...")
    def t1() -> int:
        return 1

    @tool(name="t2", description="...")
    def t2() -> int:
        return 2

    reg.register(t1)
    reg.register(t2)

    assert "t1" in reg.list_names()
    assert "t2" in reg.list_names()
    assert reg.get("t1") is t1


@pytest.mark.asyncio
async def test_tool_registry_execute():
    reg = ToolRegistry()

    @tool(name="multiply", description="Multiply")
    async def multiply(x: int, y: int) -> int:
        return x * y

    reg.register(multiply)
    result = await reg.execute("multiply", x=3, y=4)
    assert result == 12


@pytest.mark.asyncio
async def test_tool_execution_error():
    @tool(name="fail", description="...")
    async def fail():
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        await fail.execute()
