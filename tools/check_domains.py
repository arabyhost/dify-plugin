import re
from collections.abc import Generator
from typing import Any

from arabyhost_client import ArabyHostError, call, text
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class CheckDomainsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        names = [n.lower() for n in re.split(r"[\s,]+", text(tool_parameters, "domains", True)) if n]
        if len(names) > 50:
            raise ArabyHostError("Check at most 50 names at a time.")
        found = call(self.runtime.credentials, "POST", "/domains/check", {"domains": names})
        yield self.create_json_message(found)
        yield self.create_text_message("\n".join(map(_line, found.get("data") or [])))


def _line(answer: dict[str, Any]) -> str:
    if answer.get("available"):
        price = answer.get("price") or {}
        return f"{answer.get('domain')}: free, {price.get('register')} {price.get('currency')} a year"
    if answer.get("available") is None:
        return f"{answer.get('domain')}: no clear answer, try again"
    return f"{answer.get('domain')}: not available ({answer.get('reason')})"
