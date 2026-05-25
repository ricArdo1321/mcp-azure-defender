# mcp-azure-defender

MCP server for Microsoft Sentinel and Microsoft 365 Defender. Exposes KQL queries and incident management as tools for Claude.

## Tools

| Tool | Description |
|---|---|
| `run_kql_query_tool` | Execute KQL against Sentinel Log Analytics workspace |
| `list_incidents_tool` | List Sentinel incidents with status/severity filters |
| `get_incident_details_tool` | Get full incident: alerts, entities, description |
| `defender_advanced_hunting_tool` | Execute KQL against M365 Defender Advanced Hunting tables |

All tools accept `timespan` in ISO 8601 duration format (`P1D`, `PT1H`, `P7D`).  
All tools return `{"error": "...", "code": "..."}` on failure — Claude sees the error and can explain it.

## Architecture

```
Claude Desktop
    │ stdio (MCP)
    ▼
main.py  (FastMCP server)
    ├── tools/sentinel.py     run_kql_query · list_incidents · get_incident_details
    │       └── clients/sentinel_client.py   (azure-monitor-query + azure-mgmt-securityinsight)
    └── tools/defender.py     defender_advanced_hunting
            └── clients/defender_client.py   (httpx → api.security.microsoft.com)
config.py  (process env + Windows user env fallback for Sentinel settings)
```

Auth: `AzureCliCredential` — uses your active `az login` session. No secrets in code or config.

## Requirements

- Python 3.11+
- [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli) — logged in with `az login`
- Access to a Microsoft Sentinel Log Analytics workspace
- `AdvancedQuery.Read` delegated permission and the `View Data` role in Defender (for Defender tool)

## Environment Variables

| Variable | Description | How to find |
|---|---|---|
| `AZURE_SUBSCRIPTION_ID` | Azure subscription ID | `az account show --query id -o tsv` |
| `AZURE_RESOURCE_GROUP` | Resource group of the Sentinel workspace | Azure Portal or `az group list` |
| `SENTINEL_WORKSPACE_NAME` | Sentinel workspace name | `az monitor log-analytics workspace list` |
| `LOG_ANALYTICS_WORKSPACE_ID` | Log Analytics workspace GUID | `az monitor log-analytics workspace show --resource-group <rg> --workspace-name <ws> --query customerId -o tsv` |

## Installation

### Option A — uvx from GitHub (recommended, no clone needed)

Add to `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "azure-defender": {
      "command": "uvx",
      "args": ["--from", "mcp-azure-defender @ https://github.com/ricArdo1321/mcp-azure-defender/archive/refs/heads/main.zip", "mcp-azure-defender"],
      "env": {}
    }
  }
}
```

Set env vars at user level (persist across sessions and stay out of the JSON):

```powershell
[System.Environment]::SetEnvironmentVariable("AZURE_SUBSCRIPTION_ID", "<your-sub-id>", "User")
[System.Environment]::SetEnvironmentVariable("AZURE_RESOURCE_GROUP", "<your-rg>", "User")
[System.Environment]::SetEnvironmentVariable("SENTINEL_WORKSPACE_NAME", "<your-ws>", "User")
[System.Environment]::SetEnvironmentVariable("LOG_ANALYTICS_WORKSPACE_ID", "<your-la-id>", "User")
```

On Windows, the MCP falls back to these user-scoped values when Claude Desktop
does not forward them to its child process.

Restart Claude Desktop. `uvx` installs and runs the package automatically on first launch.

### Option B — Local clone

```bash
git clone https://github.com/ricArdo1321/mcp-azure-defender
cd mcp-azure-defender
pip install -e .
```

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "azure-defender": {
      "command": "python",
      "args": ["C:\\path\\to\\mcp-azure-defender\\main.py"],
      "env": {}
    }
  }
}
```

## Usage Examples

Once registered, ask Claude:

```
List active High severity incidents from the last 7 days
```

```
Run this KQL and summarize the results:
SecurityAlert
| where AlertSeverity == "High"
| summarize count() by AlertName
| order by count_ desc
```

```
Get full details for incident <incident-id> including entities and alerts
```

```
Search for devices with suspicious process activity in the last 24 hours:
DeviceProcessEvents
| where FileName in ("powershell.exe", "cmd.exe", "wscript.exe")
| where InitiatingProcessFileName !in ("explorer.exe", "svchost.exe")
| limit 20
```

## Development

```bash
git clone https://github.com/ricArdo1321/mcp-azure-defender
cd mcp-azure-defender
pip install -e ".[dev]"
pytest -v  # 21 tests, all mocked — no Azure connectivity required
```

See [SETUP.md](SETUP.md) for full connectivity testing and troubleshooting.

## Troubleshooting

**`Missing required env vars`** — Set all 4 variables in the Windows user environment and restart Claude Desktop.

**`Run 'az login' first`** — Run `az login` and `az account set --subscription <id>`.

**`403 Forbidden` from Defender** — Account lacks `AdvancedQuery.Read` or the Defender `View Data` role. Contact your Microsoft Entra administrator.

**`Partial query result`** — Query exceeded Log Analytics row limits. Add more filters or narrow the timespan.

**Tools not appearing in Claude Desktop** — Check `%APPDATA%\Claude\claude_desktop_config.json` is valid JSON and restart Claude Desktop.

**An update is not taking effect** — `uvx` can retain a wheel built from an
earlier `main.zip`. Run `uv cache clean mcp-azure-defender` or use a ZIP URL
pinned to the desired GitHub commit.
