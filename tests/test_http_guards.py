"""Loopback + traversal guards for the storefront-catalog daemon.

Live-server tests on an ephemeral port (never :8143): Host allowlisting,
trusted-origin CORS echo, payload-id traversal rejection, generic error
bodies, and security headers on API + static responses.
"""
import http.client
import json
import threading
import unittest
from http.server import HTTPServer

from server import (
    SovereignCatalogHandler,
    _cors_origin,
    _is_local_origin,
    _is_trusted_host,
)

GUARD_PORT = 18232


def _raw(method, target, host="127.0.0.1", origin=None):
    conn = http.client.HTTPConnection("127.0.0.1", GUARD_PORT, timeout=5.0)
    hdrs = {"Host": host}
    if origin is not None:
        hdrs["Origin"] = origin
    conn.request(method, target, headers=hdrs)
    resp = conn.getresponse()
    payload = resp.read()
    headers = dict(resp.getheaders())
    conn.close()
    return resp.status, headers, payload


class TestCatalogHelpers(unittest.TestCase):
    def test_trusted_hosts(self):
        self.assertTrue(_is_trusted_host("127.0.0.1:18232"))
        self.assertTrue(_is_trusted_host("localhost"))
        self.assertTrue(_is_trusted_host("[::1]:18232"))
        self.assertFalse(_is_trusted_host("evil.example"))
        self.assertFalse(_is_trusted_host("8.8.8.8"))
        self.assertFalse(_is_trusted_host(""))
        self.assertFalse(_is_trusted_host(None))

    def test_local_origin(self):
        self.assertTrue(_is_local_origin(None))
        self.assertTrue(_is_local_origin("http://127.0.0.1:3000"))
        self.assertFalse(_is_local_origin("https://evil.example"))


class TestCatalogLiveGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = HTTPServer(("127.0.0.1", GUARD_PORT), SovereignCatalogHandler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def test_evil_host_403(self):
        status, _, _ = _raw("GET", "/health", host="evil.example")
        self.assertEqual(status, 403)
        status, _, _ = _raw("GET", "/api/catalog", host="8.8.8.8")
        self.assertEqual(status, 403)

    def test_health_ok(self):
        status, _, payload = _raw("GET", "/health")
        self.assertEqual(status, 200)
        data = json.loads(payload.decode())
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["total_listings"], 10)

    def test_banner_and_security_headers(self):
        status, headers, _ = _raw("GET", "/api/products")
        self.assertEqual(status, 200)
        self.assertTrue(headers.get("Server", "").startswith("StorefrontCatalog"))
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "http://127.0.0.1")
        self.assertEqual(headers.get("Vary"), "Origin")
        self.assertIn("nosniff", headers.get("X-Content-Type-Options", ""))
        self.assertIn("frame-ancestors", headers.get("Content-Security-Policy", ""))

    def test_static_headers(self):
        status, headers, _ = _raw("GET", "/index.html")
        self.assertEqual(status, 200)
        self.assertIn("nosniff", headers.get("X-Content-Type-Options", ""))
        self.assertIn("frame-ancestors", headers.get("Content-Security-Policy", ""))

    def test_trusted_origin_echoed(self):
        _, headers, _ = _raw("GET", "/health", origin="http://localhost:3000")
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "http://localhost:3000")

    def test_payload_traversal_rejected(self):
        for evil in (
            "/api/payloads/../../server",
            "/api/payloads/..%2f..%2fserver",
            "/api/payloads/%2e%2e/%2e%2e/etc/passwd",
            "/api/payloads//etc/passwd",
            "/api/payloads/C:/Windows/win",
        ):
            status, _, payload = _raw("GET", evil)
            self.assertEqual(status, 404, evil)
            self.assertNotIn(b"root:", payload)
            self.assertNotIn(b"def ", payload)

    def test_payload_not_found_404(self):
        status, _, payload = _raw("GET", "/api/payloads/no-such-product-xyz")
        self.assertEqual(status, 404)
        self.assertIn("error", json.loads(payload.decode()))

    def test_static_traversal_safe(self):
        status, _, payload = _raw("GET", "/../../etc/passwd")
        self.assertIn(status, (403, 404))
        self.assertNotIn(b"root:", payload)

    def test_no_directory_listing(self):
        status, _, payload = _raw("GET", "/assets/")
        self.assertIn(status, (403, 404))

    def test_drafts_endpoint(self):
        status, _, payload = _raw("GET", "/api/drafts")
        self.assertEqual(status, 200)
        data = json.loads(payload.decode())
        self.assertIn("schema_version", data)


if __name__ == "__main__":
    unittest.main()
