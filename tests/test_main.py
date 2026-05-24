# tests/test_main.py
import pytest
from unittest.mock import patch, MagicMock


def test_server_has_four_tools():
    """Verify all 4 tools are registered on the MCP server."""
    with patch("tools.sentinel.get_config") as mock_cfg:
        mock_cfg.return_value = {
            "AZURE_SUBSCRIPTION_ID": "sub",
            "AZURE_RESOURCE_GROUP": "rg",
            "SENTINEL_WORKSPACE_NAME": "ws",
            "LOG_ANALYTICS_WORKSPACE_ID": "la",
        }
        import main
        tool_names = set(main.mcp._tool_manager._tools.keys())
    assert "run_kql_query_tool" in tool_names
    assert "list_incidents_tool" in tool_names
    assert "get_incident_details_tool" in tool_names
    assert "defender_advanced_hunting_tool" in tool_names
