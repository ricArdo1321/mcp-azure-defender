import re
from datetime import timedelta
from config import get_config
from clients.sentinel_client import SentinelClient

_ISO_DURATION_RE = re.compile(
    r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?"
)


def _parse_timespan(timespan: str) -> timedelta:
    m = _ISO_DURATION_RE.fullmatch(timespan)
    if not m or not any(m.groups()):
        raise ValueError(f"Invalid ISO 8601 duration: {timespan!r}")
    days = int(m.group(1) or 0)
    hours = int(m.group(2) or 0)
    minutes = int(m.group(3) or 0)
    seconds = int(m.group(4) or 0)
    return timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)


def _get_client() -> SentinelClient:
    cfg = get_config()
    return SentinelClient(
        workspace_id=cfg["LOG_ANALYTICS_WORKSPACE_ID"],
        subscription_id=cfg["AZURE_SUBSCRIPTION_ID"],
        resource_group=cfg["AZURE_RESOURCE_GROUP"],
        workspace_name=cfg["SENTINEL_WORKSPACE_NAME"],
    )


def run_kql_query(query: str, timespan: str = "P1D") -> list[dict] | dict:
    try:
        client = _get_client()
        return client.run_kql(query, _parse_timespan(timespan))
    except Exception as e:
        return {"error": str(e), "code": type(e).__name__}


def list_incidents(
    status: str | None = None,
    severity: str | None = None,
    top: int = 50,
) -> list[dict] | dict:
    try:
        return _get_client().list_incidents(status=status, severity=severity, top=top)
    except Exception as e:
        return {"error": str(e), "code": type(e).__name__}


def get_incident_details(incident_id: str) -> dict:
    try:
        return _get_client().get_incident_details(incident_id)
    except Exception as e:
        return {"error": str(e), "code": type(e).__name__}
