from datetime import timedelta
import httpx
from azure.identity import AzureCliCredential

_DEFENDER_SCOPE = "https://api.securitycenter.microsoft.com/.default"
_HUNTING_URL = "https://api.security.microsoft.com/api/advancedqueries/run"


def _timedelta_to_ago(td: timedelta) -> str:
    total_seconds = int(td.total_seconds())
    if total_seconds % 86400 == 0:
        return f"ago({total_seconds // 86400}d)"
    if total_seconds % 3600 == 0:
        return f"ago({total_seconds // 3600}h)"
    return f"ago({total_seconds}s)"


class DefenderClient:
    def __init__(self):
        self._credential = AzureCliCredential()

    def _get_token(self) -> str:
        return self._credential.get_token(_DEFENDER_SCOPE).token

    def run_hunting_query(self, query: str, timespan: timedelta) -> list[dict]:
        ago_expr = _timedelta_to_ago(timespan)
        wrapped = f"({query})\n| where Timestamp >= {ago_expr}"
        headers = {
            "Authorization": f"Bearer {self._get_token()}",
            "Content-Type": "application/json",
        }
        response = httpx.post(
            _HUNTING_URL,
            headers=headers,
            json={"Query": wrapped},
            timeout=60,
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Defender API error {response.status_code}: {response.text}"
            )
        return response.json().get("Results", [])
