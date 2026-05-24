import re
from datetime import timedelta
from clients.defender_client import DefenderClient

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


def defender_advanced_hunting(
    query: str,
    timespan: str = "P1D",
) -> list[dict] | dict:
    try:
        client = DefenderClient()
        return client.run_hunting_query(query, _parse_timespan(timespan))
    except Exception as e:
        return {"error": str(e), "code": type(e).__name__}
