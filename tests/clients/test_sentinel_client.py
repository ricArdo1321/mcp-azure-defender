# tests/clients/test_sentinel_client.py
import pytest
from datetime import timedelta
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_logs_client():
    with patch("clients.sentinel_client.LogsQueryClient") as mock_cls:
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_security_client():
    with patch("clients.sentinel_client.SecurityInsights") as mock_cls:
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance
        yield mock_instance


def make_client(workspace_id="ws-id", subscription_id="sub-id",
                resource_group="rg", workspace_name="ws"):
    from clients.sentinel_client import SentinelClient
    with patch("clients.sentinel_client.AzureCliCredential"):
        return SentinelClient(workspace_id, subscription_id, resource_group, workspace_name)


def test_run_kql_returns_rows(mock_logs_client):
    table = MagicMock()
    table.columns = ["TimeGenerated", "Computer"]
    table.rows = [["2024-01-01", "host1"], ["2024-01-02", "host2"]]
    mock_logs_client.query_workspace.return_value = MagicMock(
        status="Success", tables=[table]
    )

    client = make_client()
    result = client.run_kql("SecurityAlert | limit 2", timedelta(days=1))

    assert result == [
        {"TimeGenerated": "2024-01-01", "Computer": "host1"},
        {"TimeGenerated": "2024-01-02", "Computer": "host2"},
    ]


def test_run_kql_propagates_error(mock_logs_client):
    mock_logs_client.query_workspace.side_effect = Exception("KQL syntax error")
    client = make_client()
    with pytest.raises(Exception, match="KQL syntax error"):
        client.run_kql("bad kql {{", timedelta(days=1))


def test_list_incidents_returns_list(mock_security_client):
    inc = MagicMock()
    inc.name = "inc-001"
    inc.properties.title = "Suspicious login"
    inc.properties.severity = "High"
    inc.properties.status = "Active"
    inc.properties.created_time_utc = "2024-01-01T00:00:00Z"
    inc.properties.owner.assigned_to = "analyst@contoso.com"
    mock_security_client.incidents.list.return_value = [inc]

    client = make_client()
    result = client.list_incidents(status=None, severity=None, top=50)

    assert len(result) == 1
    assert result[0]["id"] == "inc-001"
    assert result[0]["severity"] == "High"


def test_get_incident_details_returns_dict(mock_security_client):
    inc = MagicMock()
    inc.name = "inc-001"
    inc.properties.title = "Test"
    inc.properties.severity = "Medium"
    inc.properties.status = "New"
    inc.properties.created_time_utc = "2024-01-01T00:00:00Z"
    inc.properties.owner.assigned_to = None
    inc.properties.description = "Test incident"
    mock_security_client.incidents.get.return_value = inc

    alert = MagicMock()
    alert.id = "alert-001"
    alert.properties.alert_display_name = "Alert 1"
    alert.properties.severity = "Medium"
    mock_security_client.incidents.list_alerts.return_value = MagicMock(value=[alert])

    entity = MagicMock()
    entity.kind = "Ip"
    entity.additional_properties = {"Address": "10.0.0.1"}
    mock_security_client.incidents.list_entities.return_value = MagicMock(entities=[entity])

    client = make_client()
    result = client.get_incident_details("inc-001")

    assert result["id"] == "inc-001"
    assert len(result["alerts"]) == 1
    assert len(result["entities"]) == 1
    assert result["entities"][0]["kind"] == "Ip"
