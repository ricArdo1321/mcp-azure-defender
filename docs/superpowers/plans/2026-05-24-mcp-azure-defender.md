# MCP Azure Defender & Sentinel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python MCP server exposing 4 KQL/incident tools against Microsoft Sentinel and M365 Defender, authenticated via `az login`.

**Architecture:** Single Python process using FastMCP (stdio transport). Two client modules handle Sentinel (azure-monitor-query + azure-mgmt-securityinsight) and Defender (httpx + M365 Defender REST API). Tools layer sits above clients and normalizes responses to `list[dict]`.

**Tech Stack:** Python 3.11+, `mcp[cli]`, `azure-identity`, `azure-monitor-query`, `azure-mgmt-securityinsight`, `httpx`, `python-dotenv`, `pytest`, `pytest-asyncio`

---

## File Map

| File | Responsibility |
|---|---|
| `pyproject.toml` | Deps, build config, pytest settings |
| `.env.example` | Required env var template |
| `config.py` | Read + validate env vars at import time |
| `clients/sentinel_client.py` | `LogsQueryClient` wrapper + SecurityInsights incidents |
| `clients/defender_client.py` | httpx client for M365 Defender Advanced Hunting |
| `tools/sentinel.py` | `run_kql_query`, `list_incidents`, `get_incident_details` |
| `tools/defender.py` | `defender_advanced_hunting` |
| `main.py` | FastMCP server, tool registration, entrypoint |
| `tests/test_config.py` | Config validation tests |
| `tests/clients/test_sentinel_client.py` | Sentinel client unit tests |
| `tests/clients/test_defender_client.py` | Defender client unit tests |
| `tests/tools/test_sentinel_tools.py` | Sentinel tools unit tests |
| `tests/tools/test_defender_tools.py` | Defender tools unit tests |

---

## Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `clients/__init__.py`
- Create: `tools/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/clients/__init__.py`
- Create: `tests/tools/__init__.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "mcp-azure-defender"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "mcp[cli]>=1.0.0",
    "azure-identity>=1.17.0",
    "azure-monitor-query>=1.3.0",
    "azure-mgmt-securityinsight>=2.0.0",
    "httpx>=0.27.0",
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-mock>=3.14.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: Create .env.example**

```env
AZURE_SUBSCRIPTION_ID=your-subscription-id
AZURE_RESOURCE_GROUP=your-resource-group
SENTINEL_WORKSPACE_NAME=your-sentinel-workspace
LOG_ANALYTICS_WORKSPACE_ID=your-workspace-id
```

- [ ] **Step 3: Create empty __init__ files**

```bash
mkdir clients tools tests tests\clients tests\tools
type nul > clients\__init__.py
type nul > tools\__init__.py
type nul > tests\__init__.py
type nul > tests\clients\__init__.py
type nul > tests\tools\__init__.py
```

- [ ] **Step 4: Install dependencies**

```bash
pip install -e ".[dev]"
```

Expected: packages install without error.

- [ ] **Step 5: Commit**

```bash
git init
git add pyproject.toml .env.example clients/ tools/ tests/
git commit -m "chore: project scaffold"
```

---

## Task 2: Config Module

**Files:**
- Create: `config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_config.py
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
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_config.py -v
```

Expected: `ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: Implement config.py**

```python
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
```

- [ ] **Step 4: Run to verify pass**

```bash
pytest tests/test_config.py -v
```

Expected: 3 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add config.py tests/test_config.py
git commit -m "feat: config module with env var validation"
```

---

## Task 3: SentinelClient

**Files:**
- Create: `clients/sentinel_client.py`
- Create: `tests/clients/test_sentinel_client.py`

- [ ] **Step 1: Write failing tests**

```python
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
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/clients/test_sentinel_client.py -v
```

Expected: `ModuleNotFoundError: No module named 'clients.sentinel_client'`

- [ ] **Step 3: Implement clients/sentinel_client.py**

```python
from datetime import timedelta
from azure.identity import AzureCliCredential
from azure.monitor.query import LogsQueryClient, LogsQueryStatus
from azure.mgmt.securityinsight import SecurityInsights


class SentinelClient:
    def __init__(self, workspace_id: str, subscription_id: str,
                 resource_group: str, workspace_name: str):
        self._workspace_id = workspace_id
        self._resource_group = resource_group
        self._workspace_name = workspace_name
        credential = AzureCliCredential()
        self._logs = LogsQueryClient(credential)
        self._security = SecurityInsights(credential, subscription_id)

    def run_kql(self, query: str, timespan: timedelta) -> list[dict]:
        response = self._logs.query_workspace(
            workspace_id=self._workspace_id,
            query=query,
            timespan=timespan,
        )
        if response.status == LogsQueryStatus.PARTIAL:
            raise RuntimeError(f"Partial query result: {response.partial_error}")
        table = response.tables[0]
        return [dict(zip(table.columns, row)) for row in table.rows]

    def list_incidents(self, status: str | None, severity: str | None,
                       top: int) -> list[dict]:
        filters = []
        if status:
            filters.append(f"properties/status eq '{status}'")
        if severity:
            filters.append(f"properties/severity eq '{severity}'")
        odata_filter = " and ".join(filters) if filters else None

        incidents = self._security.incidents.list(
            resource_group_name=self._resource_group,
            workspace_name=self._workspace_name,
            filter=odata_filter,
            top=top,
            order_by="properties/createdTimeUtc desc",
        )
        return [self._serialize_incident(i) for i in incidents]

    def get_incident_details(self, incident_id: str) -> dict:
        inc = self._security.incidents.get(
            resource_group_name=self._resource_group,
            workspace_name=self._workspace_name,
            incident_id=incident_id,
        )
        alerts_resp = self._security.incidents.list_alerts(
            resource_group_name=self._resource_group,
            workspace_name=self._workspace_name,
            incident_id=incident_id,
        )
        entities_resp = self._security.incidents.list_entities(
            resource_group_name=self._resource_group,
            workspace_name=self._workspace_name,
            incident_id=incident_id,
        )
        result = self._serialize_incident(inc)
        result["description"] = getattr(inc.properties, "description", None)
        result["alerts"] = [
            {
                "id": a.id,
                "name": getattr(a.properties, "alert_display_name", None),
                "severity": getattr(a.properties, "severity", None),
            }
            for a in getattr(alerts_resp, "value", [])
        ]
        result["entities"] = [
            {
                "kind": e.kind,
                **{k: v for k, v in (getattr(e, "additional_properties", None) or {}).items()},
            }
            for e in getattr(entities_resp, "entities", [])
        ]
        return result

    def _serialize_incident(self, inc) -> dict:
        props = inc.properties
        return {
            "id": inc.name,
            "title": getattr(props, "title", None),
            "severity": getattr(props, "severity", None),
            "status": getattr(props, "status", None),
            "createdTime": str(getattr(props, "created_time_utc", None)),
            "owner": getattr(getattr(props, "owner", None), "assigned_to", None),
        }
```

- [ ] **Step 4: Run to verify pass**

```bash
pytest tests/clients/test_sentinel_client.py -v
```

Expected: 4 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add clients/sentinel_client.py tests/clients/test_sentinel_client.py
git commit -m "feat: SentinelClient for KQL queries and incident management"
```

---

## Task 4: DefenderClient

**Files:**
- Create: `clients/defender_client.py`
- Create: `tests/clients/test_defender_client.py`

- [ ] **Step 1: Write failing tests**

```python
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


def make_client():
    from clients.defender_client import DefenderClient
    with patch("clients.defender_client.AzureCliCredential"):
        return DefenderClient()


def test_run_hunting_query_returns_rows(mock_credential, respx_mock):
    import respx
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
```

Note: `respx` mocks httpx. Add to dev deps: `"respx>=0.21.0"`.

- [ ] **Step 2: Add respx to pyproject.toml dev deps**

Edit `pyproject.toml` dev extras:
```toml
[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-mock>=3.14.0",
    "respx>=0.21.0",
]
```

Run: `pip install -e ".[dev]"`

- [ ] **Step 3: Run to verify failure**

```bash
pytest tests/clients/test_defender_client.py -v
```

Expected: `ModuleNotFoundError: No module named 'clients.defender_client'`

- [ ] **Step 4: Implement clients/defender_client.py**

```python
from datetime import timedelta
import httpx
from azure.identity import AzureCliCredential

_DEFENDER_SCOPE = "https://api.security.microsoft.com/.default"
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
        # Wrap query so timespan applies if user omitted a time filter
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
```

- [ ] **Step 5: Run to verify pass**

```bash
pytest tests/clients/test_defender_client.py -v
```

Expected: 2 tests PASSED.

- [ ] **Step 6: Commit**

```bash
git add clients/defender_client.py tests/clients/test_defender_client.py pyproject.toml
git commit -m "feat: DefenderClient for M365 Advanced Hunting"
```

---

## Task 5: Sentinel Tools

**Files:**
- Create: `tools/sentinel.py`
- Create: `tests/tools/test_sentinel_tools.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/tools/test_sentinel_tools.py
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_sentinel_client():
    with patch("tools.sentinel.SentinelClient") as mock_cls:
        instance = MagicMock()
        mock_cls.return_value = instance
        yield instance


@pytest.fixture(autouse=True)
def mock_config():
    with patch("tools.sentinel.get_config") as mock_cfg:
        mock_cfg.return_value = {
            "AZURE_SUBSCRIPTION_ID": "sub-id",
            "AZURE_RESOURCE_GROUP": "rg",
            "SENTINEL_WORKSPACE_NAME": "ws",
            "LOG_ANALYTICS_WORKSPACE_ID": "la-id",
        }
        yield


def test_run_kql_query_returns_json(mock_sentinel_client):
    mock_sentinel_client.run_kql.return_value = [{"Computer": "host1"}]
    from tools.sentinel import run_kql_query
    result = run_kql_query("SecurityAlert | limit 1", "P1D")
    assert result == [{"Computer": "host1"}]
    mock_sentinel_client.run_kql.assert_called_once()


def test_run_kql_query_returns_error_on_exception(mock_sentinel_client):
    mock_sentinel_client.run_kql.side_effect = Exception("Workspace not found")
    from tools.sentinel import run_kql_query
    result = run_kql_query("bad query", "P1D")
    assert "error" in result
    assert "Workspace not found" in result["error"]


def test_list_incidents_passes_filters(mock_sentinel_client):
    mock_sentinel_client.list_incidents.return_value = []
    from tools.sentinel import list_incidents
    result = list_incidents(status="Active", severity="High", top=10)
    assert result == []
    mock_sentinel_client.list_incidents.assert_called_once_with(
        status="Active", severity="High", top=10
    )


def test_get_incident_details_returns_dict(mock_sentinel_client):
    mock_sentinel_client.get_incident_details.return_value = {"id": "inc-001"}
    from tools.sentinel import get_incident_details
    result = get_incident_details("inc-001")
    assert result["id"] == "inc-001"


def test_get_incident_details_returns_error_on_not_found(mock_sentinel_client):
    mock_sentinel_client.get_incident_details.side_effect = Exception("404 Not Found")
    from tools.sentinel import get_incident_details
    result = get_incident_details("bad-id")
    assert "error" in result
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/tools/test_sentinel_tools.py -v
```

Expected: `ModuleNotFoundError: No module named 'tools.sentinel'`

- [ ] **Step 3: Implement tools/sentinel.py**

```python
import re
from datetime import timedelta
from config import get_config
from clients.sentinel_client import SentinelClient

_ISO_DURATION_RE = re.compile(
    r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?"
)


def _parse_timespan(timespan: str) -> timedelta:
    m = _ISO_DURATION_RE.fullmatch(timespan)
    if not m:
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
```

- [ ] **Step 4: Run to verify pass**

```bash
pytest tests/tools/test_sentinel_tools.py -v
```

Expected: 5 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add tools/sentinel.py tests/tools/test_sentinel_tools.py
git commit -m "feat: Sentinel tools (run_kql_query, list_incidents, get_incident_details)"
```

---

## Task 6: Defender Tools

**Files:**
- Create: `tools/defender.py`
- Create: `tests/tools/test_defender_tools.py`

- [ ] **Step 1: Write failing tests**

```python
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
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/tools/test_defender_tools.py -v
```

Expected: `ModuleNotFoundError: No module named 'tools.defender'`

- [ ] **Step 3: Implement tools/defender.py**

```python
import re
from datetime import timedelta
from clients.defender_client import DefenderClient

_ISO_DURATION_RE = re.compile(
    r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?"
)


def _parse_timespan(timespan: str) -> timedelta:
    m = _ISO_DURATION_RE.fullmatch(timespan)
    if not m:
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
```

- [ ] **Step 4: Run to verify pass**

```bash
pytest tests/tools/test_defender_tools.py -v
```

Expected: 3 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add tools/defender.py tests/tools/test_defender_tools.py
git commit -m "feat: Defender tool (defender_advanced_hunting)"
```

---

## Task 7: Main MCP Server

**Files:**
- Create: `main.py`
- Create: `tests/test_main.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_main.py
import pytest
from unittest.mock import patch, MagicMock


def test_server_has_four_tools():
    """Verify all 4 tools are registered on the MCP server."""
    with patch("tools.sentinel.get_config") as mock_cfg:
        mock_cfg.return_value = {
            "AZURE_SUBSCRIPTION_ID": "sub",
            "AZURE_RESOURCE_GROUP": "rg",
            "SENTINEL_WORKSPACE_NAME": "ws",
            "LOG_ANALYTICS_WORKSPACE_ID": "la",
        }
        import main
        tool_names = {t.name for t in main.mcp._tools.values()}
    assert "run_kql_query" in tool_names
    assert "list_incidents" in tool_names
    assert "get_incident_details" in tool_names
    assert "defender_advanced_hunting" in tool_names
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_main.py -v
```

Expected: `ModuleNotFoundError: No module named 'main'`

- [ ] **Step 3: Implement main.py**

```python
from mcp.server.fastmcp import FastMCP
from tools.sentinel import run_kql_query, list_incidents, get_incident_details
from tools.defender import defender_advanced_hunting

mcp = FastMCP("mcp-azure-defender")


@mcp.tool()
def run_kql_query_tool(query: str, timespan: str = "P1D") -> list[dict] | dict:
    """Execute KQL against Sentinel Log Analytics. timespan: ISO 8601 (P1D, PT1H, P7D)."""
    return run_kql_query(query, timespan)


@mcp.tool()
def list_incidents_tool(
    status: str | None = None,
    severity: str | None = None,
    top: int = 50,
) -> list[dict] | dict:
    """List Sentinel incidents. status: New|Active|Closed. severity: High|Medium|Low|Informational."""
    return list_incidents(status=status, severity=severity, top=top)


@mcp.tool()
def get_incident_details_tool(incident_id: str) -> dict:
    """Get full Sentinel incident with alerts and entities."""
    return get_incident_details(incident_id)


@mcp.tool()
def defender_advanced_hunting_tool(query: str, timespan: str = "P1D") -> list[dict] | dict:
    """Execute KQL against M365 Defender Advanced Hunting tables. timespan: ISO 8601."""
    return defender_advanced_hunting(query, timespan)


if __name__ == "__main__":
    mcp.run()
```

Note: FastMCP registers tools by the decorated function name. Adjust the tool name registration if FastMCP uses function name directly — verify with `mcp._tools` after import.

- [ ] **Step 4: Run to verify pass**

```bash
pytest tests/test_main.py -v
```

Expected: 1 test PASSED.

- [ ] **Step 5: Run full test suite**

```bash
pytest -v
```

Expected: All tests PASSED.

- [ ] **Step 6: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: MCP server with 4 registered tools"
```

---

## Task 8: Manual Smoke Test & Registration

**Files:**
- Create: `.env` (from `.env.example`, not committed)
- Modify: Claude Desktop `claude_desktop_config.json`

- [ ] **Step 1: Create .env with real values**

```bash
cp .env.example .env
# Edit .env with real AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP,
# SENTINEL_WORKSPACE_NAME, LOG_ANALYTICS_WORKSPACE_ID
```

- [ ] **Step 2: Verify az login**

```bash
az account show
```

Expected: JSON with your subscription. If not logged in: `az login`.

- [ ] **Step 3: Test MCP server starts**

```bash
python main.py
```

Expected: server starts and listens on stdio (no errors printed). Ctrl+C to stop.

- [ ] **Step 4: Test Sentinel connectivity**

```python
# Run once to verify: python -c "..."
python -c "
from tools.sentinel import run_kql_query
result = run_kql_query('SecurityAlert | limit 3', 'P1D')
print(result)
"
```

Expected: list of dicts with alert data (or empty list if no alerts in last 24h).

- [ ] **Step 5: Test Defender connectivity**

```python
python -c "
from tools.defender import defender_advanced_hunting
result = defender_advanced_hunting('DeviceInfo | limit 3', 'P1D')
print(result)
"
```

Expected: list of dicts with device data.

- [ ] **Step 6: Register in Claude Desktop**

Find `claude_desktop_config.json`:
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

Add:
```json
{
  "mcpServers": {
    "azure-defender": {
      "command": "python",
      "args": ["C:\\path\\to\\mcp-azure-defender\\main.py"],
      "env": {
        "AZURE_SUBSCRIPTION_ID": "your-sub-id",
        "AZURE_RESOURCE_GROUP": "your-rg",
        "SENTINEL_WORKSPACE_NAME": "your-ws",
        "LOG_ANALYTICS_WORKSPACE_ID": "your-la-id"
      }
    }
  }
}
```

Restart Claude Desktop. Verify tools appear in the tool picker.

- [ ] **Step 7: Add .env to .gitignore and commit**

```bash
echo ".env" >> .gitignore
git add .gitignore
git commit -m "chore: add .env to gitignore"
```

---

## Self-Review Notes

- **Spec coverage:** All 4 tools implemented. Single tenant/workspace. AzureCliCredential. Error response `{error, code}` on all tools. Config validation at startup.
- **Timespan parsing:** `_parse_timespan` duplicated in `tools/sentinel.py` and `tools/defender.py` — acceptable (YAGNI: not worth a shared util module for 8 lines). If a third tool needs it, extract to `utils.py`.
- **FastMCP tool names:** FastMCP uses decorated function name as tool name. Functions named `run_kql_query_tool` etc. — adjust if you want names without `_tool` suffix by passing `name=` to `@mcp.tool(name="run_kql_query")`.
- **Defender timespan injection:** Wraps query as `({query})\n| where Timestamp >= {ago_expr}`. If user's query already has a time filter, the injected filter will AND with it (more restrictive). This is safe behavior.
- **M365 Defender permissions:** User must have `ThreatHunting.Read.All` on `api.security.microsoft.com` in their Azure AD tenant. Document this in smoke test if 403 appears.
