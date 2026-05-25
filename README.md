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
config.py  (process env + Windows registry fallback for Sentinel settings)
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

Edit the Claude Desktop config for your platform:

| Platform | Config path |
|---|---|
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Linux | `~/.config/claude/claude_desktop_config.json` |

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

Set env vars so the MCP can read them:

**Windows** (PowerShell — user-scoped, persists; MCP has a registry fallback if Claude Desktop drops them):

```powershell
[System.Environment]::SetEnvironmentVariable("AZURE_SUBSCRIPTION_ID", "<your-sub-id>", "User")
[System.Environment]::SetEnvironmentVariable("AZURE_RESOURCE_GROUP", "<your-rg>", "User")
[System.Environment]::SetEnvironmentVariable("SENTINEL_WORKSPACE_NAME", "<your-ws>", "User")
[System.Environment]::SetEnvironmentVariable("LOG_ANALYTICS_WORKSPACE_ID", "<your-la-id>", "User")
```

**macOS / Linux** — add to `~/.zshrc`, `~/.bashrc`, or `~/.zshenv`:

```bash
export AZURE_SUBSCRIPTION_ID="<your-sub-id>"
export AZURE_RESOURCE_GROUP="<your-rg>"
export SENTINEL_WORKSPACE_NAME="<your-ws>"
export LOG_ANALYTICS_WORKSPACE_ID="<your-la-id>"
```

On macOS/Linux, Claude Desktop is a GUI app and may not inherit shell env vars. If tools
fail with `Missing required env vars`, add the four variables to the `env` block in the
JSON config above (values as strings) — that is the most reliable cross-platform method.

Restart Claude Desktop. `uvx` installs and runs the package automatically on first launch.

### Option B — Local clone

```bash
git clone https://github.com/ricArdo1321/mcp-azure-defender
cd mcp-azure-defender
pip install -e .
```

Add to `claude_desktop_config.json` (see path table in Option A):

**Windows:**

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

**macOS / Linux:**

```json
{
  "mcpServers": {
    "azure-defender": {
      "command": "python",
      "args": ["/path/to/mcp-azure-defender/main.py"],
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

**`Missing required env vars`** — Set all 4 env vars (see Installation) and restart Claude Desktop. On macOS/Linux, add them to the `env` block in the JSON config if shell exports aren't picked up by the GUI app.

**`Run 'az login' first`** — Run `az login` and `az account set --subscription <id>`.

**`403 Forbidden` from Defender** — Account lacks `AdvancedQuery.Read` or the Defender `View Data` role. Contact your Microsoft Entra administrator.

**`Partial query result`** — Query exceeded Log Analytics row limits. Add more filters or narrow the timespan.

**Tools not appearing in Claude Desktop** — Validate the config JSON for your platform (see path table in Option A) and restart Claude Desktop.

**An update is not taking effect** — `uvx` can retain a wheel built from an
earlier `main.zip`. Run `uv cache clean mcp-azure-defender` or use a ZIP URL
pinned to the desired GitHub commit.
