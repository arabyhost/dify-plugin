from collections.abc import Generator
from typing import Any

from arabyhost_client import call, domain, text
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class AddDnsRecordTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        record: dict[str, Any] = {
            "type": text(tool_parameters, "type", True).upper(),
            "host": text(tool_parameters, "host", True),
            "value": text(tool_parameters, "value", True),
        }
        if record["type"] == "MX":
            record["priority"] = int(tool_parameters.get("priority") or 10)
        found = call(self.runtime.credentials, "POST", f"/domains/{domain(tool_parameters)}/dns/records", record)
        yield self.create_json_message(found)
        added = (found.get("data") or {}).get("record") or {}
        yield self.create_text_message(f"The {record['type']} record at {record['host']} is in place, id {added.get('id')}.")
