
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.agent import (
    ALLOWED_MCP_TOOLS,
    run_agent,
)


class FakeMCPClient:
    def __init__(self, tools):
        self.tools = tools
        self.list_tools = AsyncMock(
            return_value=SimpleNamespace(tools=tools)
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


def make_tool(name):
    return SimpleNamespace(
        name=name,
        input_schema={},
        description=f"Test tool: {name}",
    )


@pytest.mark.anyio
async def test_run_agent_rejects_unauthorized_mcp_tool():
    tool_names = ALLOWED_MCP_TOOLS | {"delete_all_users"}
    tools = [make_tool(name) for name in tool_names]

    fake_client = FakeMCPClient(tools)

    with (
        patch(
            "backend.agent.Client",
            return_value=fake_client,
        ),
        patch(
            "backend.agent.build_gemini_tools"
        ) as build_tools,
        patch(
            "backend.agent.gemini.models.generate_content"
        ) as generate_content,
    ):
        with pytest.raises(
            RuntimeError,
            match="unauthorized tools",
        ):
            await run_agent(
                message="Find vegetarian restaurants.",
                token="test-token",
                session_id="security-test-session",
            )

    build_tools.assert_not_called()
    generate_content.assert_not_called()
    fake_client.list_tools.assert_awaited_once()


@pytest.mark.anyio
async def test_run_agent_rejects_missing_mcp_tool():
    tool_names = ALLOWED_MCP_TOOLS - {"place_order"}
    tools = [make_tool(name) for name in tool_names]

    fake_client = FakeMCPClient(tools)

    with (
        patch(
            "backend.agent.Client",
            return_value=fake_client,
        ),
        patch(
            "backend.agent.build_gemini_tools"
        ) as build_tools,
        patch(
            "backend.agent.gemini.models.generate_content"
        ) as generate_content,
    ):
        with pytest.raises(
            RuntimeError,
            match="Required MCP tools are missing",
        ):
            await run_agent(
                message="Find vegetarian restaurants.",
                token="test-token",
                session_id="missing-tool-test-session",
            )

    build_tools.assert_not_called()
    generate_content.assert_not_called()
    fake_client.list_tools.assert_awaited_once()
