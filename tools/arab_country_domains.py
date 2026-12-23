import json
from collections.abc import Generator
from typing import Any

from arabyhost_client import country_domains, text
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class ArabCountryDomainsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        found = country_domains(text(tool_parameters, "tld").lower().lstrip("."))
        yield self.create_json_message(found)
        yield self.create_text_message(json.dumps(found.get("data"), ensure_ascii=False))
