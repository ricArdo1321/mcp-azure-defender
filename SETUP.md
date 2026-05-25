# Setup Guide

## Prerequisites

- Python 3.11+
- [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli) installed
- [uv](https://docs.astral.sh/uv/getting-started/installation/) installed (for uvx method)
- Access to a Microsoft Sentinel workspace
- Access to Microsoft 365 Defender (for Advanced Hunting)

## Step 1 — Authenticate with Azure

```bash
az login
az account set --subscription <your-subscription-id>
```

For Defender Advanced Hunting through this server, your account needs the delegated
`AdvancedQuery.Read` permission and the `View Data` role in Defender.

## Step 2 — Find your workspace values

```bash
# Subscription ID
az account show --query id -o tsv

# List all Log Analytics workspaces (shows name, resource group, and workspace ID)
az monitor log-analytics workspace list \
  --query "[].{rg:resourceGroup, name:name, workspaceId:customerId}" \
  -o table
```

## Step 3 — Set environment variables

```powershell
[System.Environment]::SetEnvironmentVariable("AZURE_SUBSCRIPTION_ID", "<your-sub-id>", "User")
[System.Environment]::SetEnvironmentVariable("AZURE_RESOURCE_GROUP", "<your-rg>", "User")
[System.Environment]::SetEnvironmentVariable("SENTINEL_WORKSPACE_NAME", "<your-ws-name>", "User")
[System.Environment]::SetEnvironmentVariable("LOG_ANALYTICS_WORKSPACE_ID", "<your-ws-guid>", "User")
```

Restart your terminal after setting. Variables persist across sessions.
On Windows, the MCP reads these user-scoped values directly if Claude Desktop
does not forward them to its child process; do not place their values in the JSON.

## Step 4 — Register in Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json` and add:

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

Restart Claude Desktop. `uvx` downloads and installs the package from GitHub on first launch.

## Step 5 — Verify connectivity

```python
# Run from the project directory after pip install -e .
python -c "
from tools.sentinel import run_kql_query
print(run_kql_query('SecurityAlert | limit 3', 'P7D'))
"
```

Expected: list of alert dicts (empty list if no alerts in timespan — not an error).

```python
python -c "
from tools.sentinel import list_incidents
print(list_incidents(status='Active', top=5))
"
```

```python
python -c "
from tools.defender import defender_advanced_hunting
print(defender_advanced_hunting('DeviceInfo | limit 3', 'P1D'))
"
```

## Development setup

```bash
git clone https://github.com/ricArdo1321/mcp-azure-defender
cd mcp-azure-defender
pip install -e ".[dev]"
pytest -v  # 21 tests, no Azure connectivity required
```

## Troubleshooting

| Error | Fix |
|---|---|
| `Missing required env vars` | Set all 4 variables in the Windows user environment and restart Claude Desktop |
| `Run 'az login' first` | Run `az login` and set subscription |
| `403 Forbidden` (Defender) | Account lacks `AdvancedQuery.Read` or the Defender `View Data` role — contact your Microsoft Entra administrator |
| `Partial query result` | Add filters or narrow timespan |
| Tools not in Claude Desktop | Validate JSON in `claude_desktop_config.json`, restart Claude Desktop |
| Updated code is not loaded | Run `uv cache clean mcp-azure-defender` or configure a ZIP URL pinned to the required GitHub commit |
