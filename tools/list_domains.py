import json
from collections.abc import Generator
from typing import Any

from arabyhost_client import call
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class ListDomainsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        page = max(1, int(tool_parameters.get("page") or 1))
        found = call(self.runtime.credentials, "GET", f"/domains?page={page}")
        yield self.create_json_message(found)
        yield self.create_text_message(json.dumps(found.get("data"), ensure_ascii=False))
