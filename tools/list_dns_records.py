import json
from collections.abc import Generator
from typing import Any

from arabyhost_client import call, domain
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class ListDnsRecordsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        found = call(self.runtime.credentials, "GET", f"/domains/{domain(tool_parameters)}/dns")
        yield self.create_json_message(found)
        yield self.create_text_message(json.dumps(found.get("data"), ensure_ascii=False))
