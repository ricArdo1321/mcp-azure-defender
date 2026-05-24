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


def main():
    mcp.run()


if __name__ == "__main__":
    main()
