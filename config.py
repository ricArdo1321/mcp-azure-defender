import os
from dotenv import load_dotenv

load_dotenv()

_REQUIRED = [
    "AZURE_SUBSCRIPTION_ID",
    "AZURE_RESOURCE_GROUP",
    "SENTINEL_WORKSPACE_NAME",
    "LOG_ANALYTICS_WORKSPACE_ID",
]


def get_config() -> dict[str, str]:
    values = {k: os.getenv(k, "") for k in _REQUIRED}
    missing = [k for k, v in values.items() if not v]
    if missing:
        raise EnvironmentError(f"Missing required env vars: {', '.join(missing)}")
    return values
