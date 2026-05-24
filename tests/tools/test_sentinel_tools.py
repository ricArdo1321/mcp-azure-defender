# tests/tools/test_sentinel_tools.py
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_sentinel_client():
    with patch("tools.sentinel.SentinelClient") as mock_cls:
        instance = MagicMock()
        mock_cls.return_value = instance
        yield instance


@pytest.fixture(autouse=True)
def mock_config():
    with patch("tools.sentinel.get_config") as mock_cfg:
        mock_cfg.return_value = {
            "AZURE_SUBSCRIPTION_ID": "sub-id",
            "AZURE_RESOURCE_GROUP": "rg",
            "SENTINEL_WORKSPACE_NAME": "ws",
            "LOG_ANALYTICS_WORKSPACE_ID": "la-id",
        }
        yield


def test_run_kql_query_returns_json(mock_sentinel_client):
    mock_sentinel_client.run_kql.return_value = [{"Computer": "host1"}]
    from tools.sentinel import run_kql_query
    result = run_kql_query("SecurityAlert | limit 1", "P1D")
    assert result == [{"Computer": "host1"}]
    mock_sentinel_client.run_kql.assert_called_once()


def test_run_kql_query_returns_error_on_exception(mock_sentinel_client):
    mock_sentinel_client.run_kql.side_effect = Exception("Workspace not found")
    from tools.sentinel import run_kql_query
    result = run_kql_query("bad query", "P1D")
    assert "error" in result
    assert "Workspace not found" in result["error"]


def test_list_incidents_passes_filters(mock_sentinel_client):
    mock_sentinel_client.list_incidents.return_value = []
    from tools.sentinel import list_incidents
    result = list_incidents(status="Active", severity="High", top=10)
    assert result == []
    mock_sentinel_client.list_incidents.assert_called_once_with(
        status="Active", severity="High", top=10
    )


def test_get_incident_details_returns_dict(mock_sentinel_client):
    mock_sentinel_client.get_incident_details.return_value = {"id": "inc-001"}
    from tools.sentinel import get_incident_details
    result = get_incident_details("inc-001")
    assert result["id"] == "inc-001"


def test_get_incident_details_returns_error_on_not_found(mock_sentinel_client):
    mock_sentinel_client.get_incident_details.side_effect = Exception("404 Not Found")
    from tools.sentinel import get_incident_details
    result = get_incident_details("bad-id")
    assert "error" in result
