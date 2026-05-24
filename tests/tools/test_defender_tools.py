# tests/tools/test_defender_tools.py
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_defender_client():
    with patch("tools.defender.DefenderClient") as mock_cls:
        instance = MagicMock()
        mock_cls.return_value = instance
        yield instance


def test_defender_advanced_hunting_returns_rows(mock_defender_client):
    mock_defender_client.run_hunting_query.return_value = [
        {"DeviceId": "abc", "ActionType": "ProcessCreated"}
    ]
    from tools.defender import defender_advanced_hunting
    result = defender_advanced_hunting("DeviceEvents | limit 1", "P1D")
    assert len(result) == 1
    assert result[0]["DeviceId"] == "abc"
    mock_defender_client.run_hunting_query.assert_called_once()


def test_defender_advanced_hunting_returns_error_on_exception(mock_defender_client):
    mock_defender_client.run_hunting_query.side_effect = RuntimeError("403 Forbidden")
    from tools.defender import defender_advanced_hunting
    result = defender_advanced_hunting("DeviceEvents | limit 1", "PT1H")
    assert "error" in result
    assert "403 Forbidden" in result["error"]


def test_defender_advanced_hunting_default_timespan(mock_defender_client):
    mock_defender_client.run_hunting_query.return_value = []
    from tools.defender import defender_advanced_hunting
    defender_advanced_hunting("DeviceEvents | limit 1")
    call_args = mock_defender_client.run_hunting_query.call_args
    from datetime import timedelta
    assert call_args[0][1] == timedelta(days=1)
