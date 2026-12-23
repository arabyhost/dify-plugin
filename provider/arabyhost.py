from typing import Any

from arabyhost_client import ArabyHostError, call
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class ArabyHostProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Without a key only the free tool works. With one, the account is read and nothing changes."""
        if not str(credentials.get("api_key") or "").strip():
            return
        try:
            call(credentials, "GET", "/account")
        except ArabyHostError as err:
            raise ToolProviderCredentialValidationError(str(err)) from None
