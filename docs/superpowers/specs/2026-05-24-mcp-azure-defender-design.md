# MCP Azure Defender & Sentinel — Design Spec

**Date:** 2026-05-24  
**Status:** Approved  
**Scope:** Single tenant, single Log Analytics workspace

---

## 1. Goal

MCP server in Python that exposes 4 tools to Claude for querying Microsoft Sentinel and Microsoft 365 Defender via KQL. Primary use cases: incident response, reporting, and SOC automation.

---

## 2. Architecture

```
Claude Code / Claude Desktop
        │
        │ MCP stdio transport
        ▼
┌─────────────────────────────────────────┐
│         mcp-azure-defender (Python)     │
│                                         │
│  ┌─────────────┐  ┌──────────────────┐  │
│  │SentinelClient│  │ DefenderClient   │  │
│  │ (azure-sdk) │  │ (httpx + token)  │  │
│  └──────┬──────┘  └────────┬─────────┘  │
│         │                  │            │
│  ┌──────▼──────────────────▼─────────┐  │
│  │         Tool Router               │  │
│  │  run_kql_query                    │  │
│  │  list_incidents                   │  │
│  │  get_incident_details             │  │
│  │  defender_advanced_hunting        │  │
│  └───────────────────────────────────┘  │
│                                         │
│  Auth: AzureCliCredential (az login)   │
│  Config: env vars                       │
└─────────────────────────────────────────┘
        │                    │
        ▼                    ▼
  Log Analytics API    M365 Defender API
  (Sentinel workspace) (security.microsoft.com)
```

### Tech Stack

| Dependency | Purpose |
|---|---|
| `mcp` | MCP server SDK (stdio transport) |
| `azure-identity` | `AzureCliCredential` (az login) |
| `azure-monitor-query` | `LogsQueryClient` — KQL against Log Analytics |
| `azure-mgmt-securityinsight` | Sentinel incidents API |
| `httpx` | M365 Defender Advanced Hunting REST calls |

---

## 3. Configuration

Environment variables (required at startup):

```env
AZURE_SUBSCRIPTION_ID=
AZURE_RESOURCE_GROUP=
SENTINEL_WORKSPACE_NAME=
LOG_ANALYTICS_WORKSPACE_ID=
```

Server fails fast on startup if any variable is missing, with an explicit error message naming the missing var.

---

## 4. Tools Contract

### `run_kql_query`
Execute arbitrary KQL against the Sentinel Log Analytics workspace.

**Input:**
```python
query: str          # KQL query
timespan: str       # ISO 8601 duration, e.g. "PT1H", "P1D", "P7D" — default "P1D"
```

**Output:** `list[dict]` — rows with typed columns  
**Target:** Log Analytics workspace (tables: SecurityAlert, SecurityIncident, SigninLogs, etc.)

---

### `list_incidents`
List Sentinel incidents with optional filters.

**Input:**
```python
status: str | None      # "New" | "Active" | "Closed" — None returns all
severity: str | None    # "High" | "Medium" | "Low" | "Informational" — None returns all
top: int                # max results, default 50
```

**Output:** `list[dict]` with fields: `id`, `title`, `severity`, `status`, `createdTime`, `owner`

---

### `get_incident_details`
Full detail for a single Sentinel incident including related alerts and entities.

**Input:**
```python
incident_id: str    # Sentinel incident ID
```

**Output:** `dict` with incident metadata + related alerts + entities (IPs, users, hosts)

---

### `defender_advanced_hunting`
Execute KQL against Microsoft 365 Defender Advanced Hunting tables.

**Input:**
```python
query: str          # KQL query
timespan: str       # ISO 8601 duration — default "P1D"
```

**Output:** `list[dict]` — rows from Defender tables (DeviceEvents, EmailEvents, IdentityLogonEvents, etc.)

---

### Error Response (all tools)
```python
{"error": "human-readable message", "code": "HTTP_STATUS_OR_SDK_CODE"}
```

---

## 5. File Structure

```
mcp-azure-defender/
├── main.py                  # MCP server entrypoint, tool registration
├── tools/
│   ├── sentinel.py          # run_kql_query, list_incidents, get_incident_details
│   └── defender.py          # defender_advanced_hunting
├── clients/
│   ├── sentinel_client.py   # LogsQueryClient + SecurityInsights wrapper
│   └── defender_client.py   # httpx client for M365 Defender API
├── config.py                # Reads and validates env vars at startup
├── .env.example             # Template with all required variables
└── pyproject.toml           # Dependencies and project metadata
```

---

## 6. Data Flow

```
Claude calls tool
  → main.py routes to tools/sentinel.py or tools/defender.py
  → tool calls client (sentinel_client.py or defender_client.py)
  → client calls Azure API with AzureCliCredential token
  → raw response normalized to list[dict]
  → returned to Claude as JSON string
```

---

## 7. Error Handling

| Condition | Behavior |
|---|---|
| `az login` not done / token expired | Error: "Run 'az login' first" |
| API timeout | Retry once with 2s backoff, then structured error |
| KQL syntax error | Propagate Azure error message verbatim |
| Missing permissions | Error includes required scope/role |
| Missing env var at startup | Fail fast, name the missing variable |

---

## 8. MCP Registration (Claude Desktop)

`claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "azure-defender": {
      "command": "python",
      "args": ["-m", "mcp_azure_defender"],
      "env": {
        "AZURE_SUBSCRIPTION_ID": "...",
        "AZURE_RESOURCE_GROUP": "...",
        "SENTINEL_WORKSPACE_NAME": "...",
        "LOG_ANALYTICS_WORKSPACE_ID": "..."
      }
    }
  }
}
```

---

## 9. Out of Scope

- Multi-tenant support
- Multiple workspaces
- Write operations (creating/closing incidents) — read-only for now
- Service Principal auth (az login only for this version)
