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
        _VALID_STATUS = {"New", "Active", "Closed"}
        _VALID_SEVERITY = {"High", "Medium", "Low", "Informational"}
        if status and status not in _VALID_STATUS:
            raise ValueError(f"Invalid status {status!r}. Must be one of: {_VALID_STATUS}")
        if severity and severity not in _VALID_SEVERITY:
            raise ValueError(f"Invalid severity {severity!r}. Must be one of: {_VALID_SEVERITY}")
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
            for e in (getattr(entities_resp, "entities", None) or [])
        ]
        return result

    def _serialize_incident(self, inc) -> dict:
        props = inc.properties
        return {
            "id": inc.name,
            "title": getattr(props, "title", None),
            "severity": getattr(props, "severity", None),
            "status": getattr(props, "status", None),
            "createdTime": getattr(props, "created_time_utc", None),
            "owner": getattr(getattr(props, "owner", None), "assigned_to", None),
        }
