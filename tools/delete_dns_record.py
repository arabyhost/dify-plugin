from collections.abc import Generator
from typing import Any
from urllib.parse import quote

from arabyhost_client import call, domain, text
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class DeleteDnsRecordTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        record = text(tool_parameters, "record_id", True)
        path = f"/domains/{domain(tool_parameters)}/dns/records/{quote(record, safe='')}"
        yield self.create_json_message(call(self.runtime.credentials, "DELETE", path))
        yield self.create_text_message(f"Record {record} was deleted.")
