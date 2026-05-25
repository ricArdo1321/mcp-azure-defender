# tests/clients/test_defender_client.py
import pytest
import httpx
from datetime import timedelta
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_credential():
    with patch("clients.defender_client.AzureCliCredential") as mock_cls:
        cred = MagicMock()
        token = MagicMock()
        token.token = "fake-bearer-token"
        cred.get_token.return_value = token
        mock_cls.return_value = cred
        yield cred


def test_run_hunting_query_returns_rows(mock_credential, respx_mock):
    from clients.defender_client import DefenderClient

    respx_mock.post("https://api.security.microsoft.com/api/advancedqueries/run").mock(
        return_value=httpx.Response(200, json={
            "Results": [
                {"DeviceId": "abc", "ActionType": "ProcessCreated"},
                {"DeviceId": "def", "ActionType": "NetworkConnection"},
            ]
        })
    )
    client = DefenderClient()
    result = client.run_hunting_query("DeviceEvents | limit 2", timedelta(days=1))
    assert len(result) == 2
    assert result[0]["DeviceId"] == "abc"


def test_run_hunting_query_raises_on_http_error(mock_credential, respx_mock):
    respx_mock.post("https://api.security.microsoft.com/api/advancedqueries/run").mock(
        return_value=httpx.Response(403, json={"error": {"message": "Forbidden"}})
    )
    from clients.defender_client import DefenderClient
    client = DefenderClient()
    with pytest.raises(RuntimeError, match="403"):
        client.run_hunting_query("DeviceEvents | limit 1", timedelta(hours=1))


def test_get_token_uses_legacy_defender_resource(mock_credential):
    from clients.defender_client import DefenderClient

    client = DefenderClient()
    client._get_token()

    mock_credential.get_token.assert_called_once_with(
        "https://api.securitycenter.microsoft.com/.default"
    )
