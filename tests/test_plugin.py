"""Runs every tool through the Dify SDK against a small server that stands in for ArabyHost."""

import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from dify_plugin import DifyPluginEnv
from dify_plugin.core.plugin_registration import PluginRegistration

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import arabyhost_client as client  # noqa: E402
from dify_plugin.errors.tool import ToolProviderCredentialValidationError  # noqa: E402

from provider.arabyhost import ArabyHostProvider  # noqa: E402
from tools.add_dns_record import AddDnsRecordTool  # noqa: E402
from tools.arab_country_domains import ArabCountryDomainsTool  # noqa: E402
from tools.check_domains import CheckDomainsTool  # noqa: E402
from tools.delete_dns_record import DeleteDnsRecordTool  # noqa: E402
from tools.list_dns_records import ListDnsRecordsTool  # noqa: E402
from tools.list_domains import ListDomainsTool  # noqa: E402

SEEN = []


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, status, data, extra=None):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        for name, value in (extra or {}).items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def handle_call(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else None
        SEEN.append((self.command, self.path, self.headers.get("Authorization"), body))
        if self.path.startswith("/data"):
            if self.path == "/data.json":
                return self.answer(200, {"data": [{"tld": "eg"}, {"tld": "sa"}]})
            if self.path == "/data/eg.json":
                return self.answer(200, {"data": {"tld": "eg", "registry": "EUN"}})
            return self.answer(404, b"<html>")
        if self.headers.get("Authorization") != "Bearer ahdp_good":
            return self.answer(401, {"error": {"code": "invalid_key", "message": "The key is wrong."}})
        if self.path == "/domains/check":
            return self.answer(200, {"data": [
                {"domain": "free.com", "available": True, "price": {"register": "13.37", "currency": "USD"}},
                {"domain": "taken.com", "available": False, "reason": "taken"},
                {"domain": "slow.com", "available": None, "reason": "try_again"}]})
        if self.path == "/domains/own.com/dns/records":
            return self.answer(409, {"error": {"code": "dns_not_active", "message": "This name uses its own nameservers."}})
        if self.path == "/domains/moved.com/dns":
            return self.answer(302, b"", {"Location": "/account"})
        if self.command == "POST":
            return self.answer(201, {"data": {"domain": "a.com", "record": {"id": "r1", **body}}})
        return self.answer(200, {"data": {"path": self.path}})

    do_GET = do_POST = do_DELETE = handle_call


class PluginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.server.server_port}"
        client.RESELLER_API, client.COUNTRY_DATA = base, base + "/data"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def run_tool(self, tool, parameters, key="ahdp_good"):
        SEEN.clear()
        messages = list(tool.from_credentials({"api_key": key}).invoke(parameters))
        return messages[0].message.json_object, messages[1].message.text

    def test_the_key_is_optional_and_checked_by_reading(self):
        SEEN.clear()
        ArabyHostProvider().validate_credentials({})
        self.assertEqual(SEEN, [])
        ArabyHostProvider().validate_credentials({"api_key": " ahdp_good "})
        self.assertEqual([s[:2] for s in SEEN], [("GET", "/account")])
        with self.assertRaises(ToolProviderCredentialValidationError) as raised:
            ArabyHostProvider().validate_credentials({"api_key": "ahdp_bad"})
        self.assertNotIn("ahdp_", str(raised.exception))

    def test_country_domains_send_no_key(self):
        self.assertIn("EUN", self.run_tool(ArabCountryDomainsTool, {"tld": ".EG"})[1])
        self.assertEqual(SEEN[0][1:3], ("/data/eg.json", None))
        self.assertEqual(len(self.run_tool(ArabCountryDomainsTool, {})[0]["data"]), 2)
        with self.assertRaisesRegex(client.ArabyHostError, "not an Arab country domain"):
            self.run_tool(ArabCountryDomainsTool, {"tld": "a/../x"})
        self.assertEqual(SEEN[0][1], "/data/a%2F..%2Fx.json")

    def test_check_domains(self):
        _, said = self.run_tool(CheckDomainsTool, {"domains": "Free.com, taken.com\nslow.com"})
        self.assertEqual(SEEN[0][3], {"domains": ["free.com", "taken.com", "slow.com"]})
        self.assertEqual(said.split("\n"), ["free.com: free, 13.37 USD a year", "taken.com: not available (taken)",
                                            "slow.com: no clear answer, try again"])
        with self.assertRaisesRegex(client.ArabyHostError, "at most 50"):
            self.run_tool(CheckDomainsTool, {"domains": " ".join(f"a{i}.com" for i in range(51))})
        self.assertEqual(SEEN, [])

    def test_records(self):
        self.run_tool(ListDnsRecordsTool, {"domain": "https://A.com/page"})
        self.assertEqual(SEEN[0][1], "/domains/a.com/dns")
        _, said = self.run_tool(AddDnsRecordTool, {"domain": "a.com", "type": "TXT", "host": "@", "value": 'v="1"', "priority": 5})
        self.assertEqual(SEEN[0][3], {"type": "TXT", "host": "@", "value": 'v="1"'})
        self.assertIn("id r1", said)
        self.run_tool(AddDnsRecordTool, {"domain": "a.com", "type": "MX", "host": "@", "value": "mail.a.com"})
        self.assertEqual(SEEN[0][3]["priority"], 10)
        self.run_tool(DeleteDnsRecordTool, {"domain": "a.com", "record_id": "r/1"})
        self.assertEqual(SEEN[0][:2], ("DELETE", "/domains/a.com/dns/records/r%2F1"))

    def test_list_domains(self):
        self.run_tool(ListDomainsTool, {})
        self.assertEqual(SEEN[0][1], "/domains?page=1")
        self.run_tool(ListDomainsTool, {"page": 3})
        self.assertEqual(SEEN[0][1], "/domains?page=3")

    def test_refusals(self):
        with self.assertRaisesRegex(client.ArabyHostError, r"own nameservers. \(dns_not_active\)"):
            self.run_tool(AddDnsRecordTool, {"domain": "own.com", "type": "A", "host": "@", "value": "192.0.2.1"})
        with self.assertRaisesRegex(client.ArabyHostError, "needs an ArabyHost domain reseller key"):
            self.run_tool(ListDomainsTool, {}, key="")
        self.assertEqual(SEEN, [])
        with self.assertRaisesRegex(client.ArabyHostError, "without JSON"):
            self.run_tool(ListDnsRecordsTool, {"domain": "moved.com"})
        self.assertEqual(len(SEEN), 1)

    def test_the_sdk_loads_the_whole_plugin(self):
        """The same loading as in Dify: every yaml file is checked and every class is found."""
        before = os.getcwd()
        os.chdir(ROOT)
        try:
            loaded = PluginRegistration(DifyPluginEnv())
        finally:
            os.chdir(before)
        self.assertEqual(loaded.configuration.name, "arabyhost")
        for name in "arab_country_domains check_domains list_domains list_dns_records add_dns_record delete_dns_record".split():
            self.assertIsNotNone(loaded.get_tool_cls("arabyhost", name), name)


if __name__ == "__main__":
    unittest.main()
