"""Calls to ArabyHost: the free Arab country domains data and the domain reseller API."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import quote

RESELLER_API = "https://panel.arabyhost.com/api/partner/v1"
COUNTRY_DATA = "https://arabyhost.com/api/v1/arab-domains"
TIMEOUT = 60
USER_AGENT = "arabyhost-dify/0.0.1"


class ArabyHostError(Exception):
    """A refusal or a failure, in words that can be shown to the person."""


class _StayOnHost(urllib.request.HTTPRedirectHandler):
    """A redirect is never followed, so the key cannot travel to another address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001, ANN201
        return None


def _read(url: str, method: str = "GET", headers: dict[str, str] | None = None, payload: bytes | None = None) -> tuple[int, Any]:
    # Built here and not at import: the Dify SDK replaces parts of ssl when it loads.
    opener = urllib.request.build_opener(_StayOnHost())
    request = urllib.request.Request(
        url, data=payload, method=method, headers={"Accept": "application/json", "User-Agent": USER_AGENT, **(headers or {})})
    try:
        with opener.open(request, timeout=TIMEOUT) as answer:
            status, raw = answer.status, answer.read()
    except urllib.error.HTTPError as err:
        status, raw = err.code, err.read()
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise ArabyHostError(f"Could not reach ArabyHost ({type(err).__name__}).") from None
    try:
        return status, json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return status, None


def call(credentials: dict[str, Any], method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """One call to the reseller API. A refusal becomes an ArabyHostError with its code."""
    key = str(credentials.get("api_key") or "").strip()
    if not key:
        raise ArabyHostError("This tool needs an ArabyHost domain reseller key. Add it in the plugin's settings.")
    headers = {"Authorization": f"Bearer {key}"}
    payload = None
    if body is not None:
        payload = json.dumps(body, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json"
    status, data = _read(RESELLER_API + path, method, headers, payload)
    if not isinstance(data, dict):
        raise ArabyHostError(f"ArabyHost answered HTTP {status} without JSON.")
    if status >= 300 or "error" in data:
        error = data.get("error") if isinstance(data.get("error"), dict) else {}
        raise ArabyHostError(f"{error.get('message') or 'ArabyHost refused the call.'} ({error.get('code') or f'HTTP_{status}'})")
    return data


def country_domains(tld: str) -> dict[str, Any]:
    """The free data. It takes no key, and none is sent."""
    if tld:
        status, data = _read(f"{COUNTRY_DATA}/{quote(tld, safe='')}.json")
        if status == 404:
            raise ArabyHostError(f".{tld} is not an Arab country domain. Leave the field empty to list all 37.")
    else:
        status, data = _read(f"{COUNTRY_DATA}.json")
    if status >= 300 or not isinstance(data, dict):
        raise ArabyHostError(f"ArabyHost answered HTTP {status} without JSON.")
    return data


def text(parameters: dict[str, Any], name: str, required: bool = False) -> str:
    value = str(parameters.get(name) or "").strip()
    if required and not value:
        raise ArabyHostError(f"{name} is required.")
    return value


def domain(parameters: dict[str, Any]) -> str:
    """The name itself, also when a whole address was pasted."""
    value = text(parameters, "domain", True).lower().removeprefix("https://").removeprefix("http://")
    return quote(value.split("/")[0].rstrip("."), safe="")
