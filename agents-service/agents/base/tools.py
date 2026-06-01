"""Tool framework for ADK agents."""
import inspect
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional, Union

from pydantic import BaseModel, Field, create_model

from shared.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Tool:
    """Tool definition (Google ADK-style)."""

    name: str
    description: str
    func: Callable[..., Union[Any, Awaitable[Any]]]
    parameters: Dict[str, Any] = field(default_factory=dict)
    is_async: bool = False
    examples: List[Dict[str, Any]] = field(default_factory=list)

    def to_openai_schema(self) -> Dict[str, Any]:
        """Convert to OpenAI function-calling schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters or {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        }

    async def execute(self, **kwargs) -> Any:
        """Execute the tool."""
        try:
            if self.is_async:
                return await self.func(**kwargs)
            return self.func(**kwargs)
        except Exception as e:
            logger.error("tool_execution_failed", tool=self.name, error=str(e))
            raise


def tool(
    name: Optional[str] = None,
    description: Optional[str] = None,
    examples: Optional[List[Dict[str, Any]]] = None,
):
    """Decorator to register a function as a tool.

    Usage:
        @tool(name="search_kb", description="Search the knowledge base")
        async def search_kb(query: str, top_k: int = 5) -> list:
            ...
    """
    def decorator(func: Callable) -> Tool:
        tool_name = name or func.__name__
        tool_desc = description or (func.__doc__ or "").strip().split("\n")[0]
        is_async = inspect.iscoroutinefunction(func)

        # Build parameter schema from signature
        sig = inspect.signature(func)
        fields = {}
        required = []
        for param_name, param in sig.parameters.items():
            if param_name == "self":
                continue
            annotation = param.annotation if param.annotation != inspect.Parameter.empty else Any
            default = param.default if param.default != inspect.Parameter.empty else ...
            if default is ...:
                required.append(param_name)
            fields[param_name] = (annotation, Field(default=default))

        ParametersModel = create_model(
            f"{tool_name}_params",
            **fields,
        ) if fields else None
        schema = ParametersModel.model_json_schema() if ParametersModel else {
            "type": "object", "properties": {}, "required": []
        }

        return Tool(
            name=tool_name,
            description=tool_desc,
            func=func,
            parameters=schema,
            is_async=is_async,
            examples=examples or [],
        )

    return decorator


class FunctionTool(Tool):
    """Tool wrapping an explicit function (alias for clarity)."""

    def __init__(self, func: Callable, name: str, description: str, **kwargs):
        is_async = inspect.iscoroutinefunction(func)
        super().__init__(
            name=name,
            description=description,
            func=func,
            is_async=is_async,
            **kwargs,
        )


class ToolRegistry:
    """Registry of available tools for an agent."""

    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            logger.warning("tool_re_register", name=tool.name)
        self._tools[tool.name] = tool

    def unregister(self, name: str) -> None:
        self._tools.pop(name, None)

    def get(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def list_names(self) -> List[str]:
        return list(self._tools.keys())

    def to_openai_schemas(self) -> List[Dict[str, Any]]:
        return [t.to_openai_schema() for t in self._tools.values()]

    async def execute(self, name: str, **kwargs) -> Any:
        tool = self.get(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found")
        return await tool.execute(**kwargs)
