
import pytest

from backend.agent import (
    ALLOWED_MCP_TOOLS,
    can_place_order_this_turn,
    validate_mcp_tool_names,
)

def test_same_turn_preview_and_placement_is_blocked():
    confirmation = {
        "confirmation_id": "test-confirmation-123456",
        "expires_at": "2026-12-26T23:59:59+00:00",
    }

    result = can_place_order_this_turn(
        False,
        confirmation,
        "yes",
    )

    assert result is False


def test_previous_turn_preview_with_explicit_approval_is_allowed():
    confirmation = {
        "confirmation_id": "test-confirmation-123456",
        "expires_at": "2026-12-26T23:59:59+00:00",
    }

    result = can_place_order_this_turn(
        True,
        confirmation,
        "yes",
    )

    assert result is True


def test_previous_turn_preview_without_approval_is_blocked():
    confirmation = {
        "confirmation_id": "test-confirmation-123456",
        "expires_at": "2026-12-26T23:59:59+00:00",
    }

    result = can_place_order_this_turn(
        True,
        confirmation,
        "What is my order total?",
    )

    assert result is False


def test_missing_confirmation_is_blocked():
    result = can_place_order_this_turn(
        True,
        None,
        "yes",
    )

    assert result is False


def test_all_eight_approved_tools_are_allowed():
    result = validate_mcp_tool_names(ALLOWED_MCP_TOOLS.copy())

    assert result == ALLOWED_MCP_TOOLS
    assert len(result) == 8


def test_unexpected_mcp_tool_is_rejected():
    server_tools = ALLOWED_MCP_TOOLS | {"delete_all_users"}

    with pytest.raises(RuntimeError, match="unauthorized tools"):
        validate_mcp_tool_names(server_tools)


def test_missing_mcp_tool_is_rejected():
    server_tools = ALLOWED_MCP_TOOLS - {"place_order"}

    with pytest.raises(RuntimeError, match="Required MCP tools are missing"):
        validate_mcp_tool_names(server_tools)


def test_multiple_unexpected_tools_are_rejected():
    server_tools = ALLOWED_MCP_TOOLS | {
        "delete_all_users",
        "export_credentials",
    }

    with pytest.raises(RuntimeError, match="unauthorized tools"):
        validate_mcp_tool_names(server_tools)
