import pytest
import os
from unittest.mock import patch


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
        with pytest.raises(EnvironmentError) as exc:
            config.get_config()
    assert "AZURE_RESOURCE_GROUP" in str(exc.value)


def test_get_config_error_names_all_missing():
    with patch.dict(os.environ, {}, clear=True):
        import importlib, config
        importlib.reload(config)
        with pytest.raises(EnvironmentError) as exc:
            config.get_config()
    msg = str(exc.value)
    assert "AZURE_SUBSCRIPTION_ID" in msg
    assert "LOG_ANALYTICS_WORKSPACE_ID" in msg
