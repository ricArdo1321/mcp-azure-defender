import pytest
import os
import sys
from unittest.mock import MagicMock, patch


def test_get_config_returns_all_vars():
    env = {
        "AZURE_SUBSCRIPTION_ID": "sub-123",
        "AZURE_RESOURCE_GROUP": "rg-soc",
        "SENTINEL_WORKSPACE_NAME": "ws-sentinel",
        "LOG_ANALYTICS_WORKSPACE_ID": "la-id-abc",
    }
    with patch.dict(os.environ, env, clear=True):
        from config import get_config
        cfg = get_config()
    assert cfg["AZURE_SUBSCRIPTION_ID"] == "sub-123"
    assert cfg["AZURE_RESOURCE_GROUP"] == "rg-soc"
    assert cfg["SENTINEL_WORKSPACE_NAME"] == "ws-sentinel"
    assert cfg["LOG_ANALYTICS_WORKSPACE_ID"] == "la-id-abc"


def test_get_config_raises_on_missing_var():
    env = {
        "AZURE_SUBSCRIPTION_ID": "sub-123",
        # AZURE_RESOURCE_GROUP missing
        "SENTINEL_WORKSPACE_NAME": "ws-sentinel",
        "LOG_ANALYTICS_WORKSPACE_ID": "la-id-abc",
    }
    with patch.dict(os.environ, env, clear=True):
        import importlib, config
        importlib.reload(config)
        with patch.object(sys, "platform", "linux"):
            with pytest.raises(EnvironmentError) as exc:
                config.get_config()
    assert "AZURE_RESOURCE_GROUP" in str(exc.value)


def test_get_config_error_names_all_missing():
    with patch.dict(os.environ, {}, clear=True):
        import importlib, config
        importlib.reload(config)
        with patch.object(sys, "platform", "linux"):
            with pytest.raises(EnvironmentError) as exc:
                config.get_config()
    msg = str(exc.value)
    assert "AZURE_SUBSCRIPTION_ID" in msg
    assert "LOG_ANALYTICS_WORKSPACE_ID" in msg


def test_get_config_reads_windows_user_environment_when_process_env_missing():
    user_values = {
        "AZURE_SUBSCRIPTION_ID": "sub-user",
        "AZURE_RESOURCE_GROUP": "rg-user",
        "SENTINEL_WORKSPACE_NAME": "ws-user",
        "LOG_ANALYTICS_WORKSPACE_ID": "la-user",
    }
    mock_winreg = MagicMock()
    mock_winreg.HKEY_CURRENT_USER = object()
    mock_winreg.QueryValueEx.side_effect = (
        lambda _key, name: (user_values[name], 1)
    )

    with (
        patch.dict(os.environ, {}, clear=True),
        patch.object(sys, "platform", "win32"),
        patch.dict(sys.modules, {"winreg": mock_winreg}),
    ):
        from config import get_config

        assert get_config() == user_values
