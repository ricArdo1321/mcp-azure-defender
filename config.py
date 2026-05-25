import os
import sys

_REQUIRED = [
    "AZURE_SUBSCRIPTION_ID",
    "AZURE_RESOURCE_GROUP",
    "SENTINEL_WORKSPACE_NAME",
    "LOG_ANALYTICS_WORKSPACE_ID",
]


def _get_windows_user_environment() -> dict[str, str]:
    import winreg

    values: dict[str, str] = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            for name in _REQUIRED:
                try:
                    value, _ = winreg.QueryValueEx(key, name)
                except FileNotFoundError:
                    continue
                if isinstance(value, str):
                    values[name] = value
    except FileNotFoundError:
        return {}
    return values


def get_config() -> dict[str, str]:
    values = {k: os.getenv(k, "") for k in _REQUIRED}
    if sys.platform == "win32" and any(not value for value in values.values()):
        user_values = _get_windows_user_environment()
        values = {
            key: value or user_values.get(key, "")
            for key, value in values.items()
        }
    missing = [k for k, v in values.items() if not v]
    if missing:
        raise EnvironmentError(f"Missing required env vars: {', '.join(missing)}")
    return values
