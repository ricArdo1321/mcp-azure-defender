# MCP Azure Defender & Sentinel — Setup Guide

## Prerequisites

- Python 3.11+
- Azure CLI installed and logged in (`az login`)
- Access to a Microsoft Sentinel workspace
- Access to Microsoft 365 Defender (for Advanced Hunting)

## Installation

```bash
pip install -e ".[dev]"
```

## Configuration

Set the required environment variables. Two options:

**Option A — Variables de entorno del sistema (Windows):**
```powershell
[System.Environment]::SetEnvironmentVariable("AZURE_SUBSCRIPTION_ID", "<your-sub-id>", "User")
[System.Environment]::SetEnvironmentVariable("AZURE_RESOURCE_GROUP", "<your-rg>", "User")
[System.Environment]::SetEnvironmentVariable("SENTINEL_WORKSPACE_NAME", "<your-ws>", "User")
[System.Environment]::SetEnvironmentVariable("LOG_ANALYTICS_WORKSPACE_ID", "<your-la-id>", "User")
```
Restart terminal after setting. Changes persist across sessions.

**Option B — Claude Desktop config (recomendado para uso con MCP):**
Set them directly in `claude_desktop_config.json` — see _Register in Claude Desktop_ section below.

To find your Log Analytics workspace ID:
```bash
az monitor log-analytics workspace show --resource-group <rg> --workspace-name <ws> --query customerId -o tsv
```

## Authentication

Authenticate with Azure CLI before starting the server:
```bash
az login
az account set --subscription <AZURE_SUBSCRIPTION_ID>
```

For M365 Defender Advanced Hunting, your account must have the `ThreatHunting.Read.All` permission on `api.security.microsoft.com`.

## Verify Installation

Run the test suite:
```bash
pytest -v
```

Expected: 18 tests passing (all mocked, no Azure connectivity required).

## Test Connectivity

After setting env vars and authenticating:

**Test Sentinel KQL:**
```python
python -c "
from tools.sentinel import run_kql_query
result = run_kql_query('SecurityAlert | limit 3', 'P1D')
print(result)
"
```

**Test Sentinel Incidents:**
```python
python -c "
from tools.sentinel import list_incidents
result = list_incidents(status='Active', top=5)
print(result)
"
```

**Test Defender Advanced Hunting:**
```python
python -c "
from tools.defender import defender_advanced_hunting
result = defender_advanced_hunting('DeviceInfo | limit 3', 'P1D')
print(result)
"
```

## Start MCP Server

```bash
python main.py
```

The server listens on stdio — Claude Desktop manages the process lifecycle.

## Register in Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "azure-defender": {
      "command": "python",
      "args": ["C:\\Users\\Ricardo\\OneDrive\\Escritorio\\proyectos\\mcp Azure-Defender\\main.py"],
      "env": {
        "AZURE_SUBSCRIPTION_ID": "<your-subscription-id>",
        "AZURE_RESOURCE_GROUP": "<your-resource-group>",
        "SENTINEL_WORKSPACE_NAME": "<your-workspace-name>",
        "LOG_ANALYTICS_WORKSPACE_ID": "<your-workspace-id>"
      }
    }
  }
}
```

Restart Claude Desktop after editing. The tools will appear in the tool picker.

## Available Tools

| Tool | Description |
|---|---|
| `run_kql_query_tool` | Execute KQL against Sentinel Log Analytics |
| `list_incidents_tool` | List Sentinel incidents with optional filters |
| `get_incident_details_tool` | Get full incident details with alerts and entities |
| `defender_advanced_hunting_tool` | Execute KQL against M365 Defender tables |

## Troubleshooting

**`error: Run 'az login' first`** — Run `az login` and retry.

**`403 Forbidden` from Defender** — Your account lacks `ThreatHunting.Read.All` on `api.security.microsoft.com`. Contact your Azure AD admin.

**`Missing required env vars`** — Set all 4 env vars (system or Claude Desktop config `env` section).

**`Partial query result`** — Query exceeded Log Analytics limits. Narrow the time range or add more filters.
