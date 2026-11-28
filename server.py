#!/usr/bin/env python3
"""Sovereign Micro-SaaS Daemon for YourDigitalSpace Master Catalog (storefront-catalog).

Serves the avant-garde showcase UI and genuine API endpoints:
- GET /health, /api/health
- GET /api/catalog (full 10-product manifest with portfolio financials)
- GET /api/products (listings array with 13/13 SEO tags and margins)
- GET /api/payloads/<id> (Printify JSON payload)
- Static asset serving from public/
Zero external runtime dependencies.
"""

import sys
import os
import re
import json
import time
import threading
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, HTTPServer
import urllib.parse

_TRUSTED_HOSTS = ("127.0.0.1", "localhost", "::1")

# Payload ids are single path segments (no slashes, no traversal, no drive).
_PAYLOAD_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def _is_trusted_host(value) -> bool:
    """True only for loopback Host headers (DNS-rebinding guard)."""
    if not value:
        return False
    host = str(value).split("@")[-1].split(",")[0].strip()
    if host.startswith("["):
        return host[1:].split("]")[0].lower() in _TRUSTED_HOSTS
    try:
        import ipaddress as _ip
        candidate = host.split(":")[0] if host.count(":") == 1 and "." in host else host
        if _ip.ip_address(candidate).is_loopback:
            return True
    except ValueError:
        pass
    return host.split(":")[0].strip().lower() in _TRUSTED_HOSTS


def _is_local_origin(origin) -> bool:
    """Browser Origin check. No Origin header = non-browser client (allowed).
    Otherwise only local pages may read this API (CSRF protection)."""
    if not origin:
        return True
    try:
        u = urllib.parse.urlparse(origin)
    except ValueError:
        return False
    return u.scheme in ("http", "https") and (u.hostname or "") in _TRUSTED_HOSTS


def _cors_origin(handler) -> str:
    origin = handler.headers.get("Origin")
    return origin if origin and _is_local_origin(origin) else "http://127.0.0.1"

ROOT_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = ROOT_DIR / "public"
MANIFEST_PATH = ROOT_DIR / "catalog_manifest.json"
START_TIME = time.time()

# Load manifest
catalog_data = {}
if MANIFEST_PATH.exists():
    try:
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            catalog_data = json.load(f)
    except Exception as e:
        print(f"[WARN] Failed to load catalog_manifest.json: {e}", file=sys.stderr)

class SovereignCatalogHandler(SimpleHTTPRequestHandler):
    server_version = "StorefrontCatalog"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def end_headers(self):
        # Hardened on every response (API + static + errors). No
        # X-Frame-Options on purpose: it cannot express an allowlist and
        # SAMEORIGIN would break the first-party Studio embed on :3000; the
        # CSP frame-ancestors allowlist below is the enforced policy.
        # NOTE: script/style 'unsafe-inline' covers this page's own first-party
        # app logic + init scripts (audited: no eval, no remote code, scripts
        # same-origin). Google Fonts allowlisted for Plus Jakarta Sans / Syne.
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "img-src 'self' data:; "
            "font-src 'self' data: https://fonts.gstatic.com; "
            "connect-src 'self' http://127.0.0.1:* http://localhost:*; "
            "frame-ancestors 'self' http://127.0.0.1:3000 http://localhost:3000 http://127.0.0.1:* http://localhost:* https://zoth.nullai.tech; "
            "base-uri 'self'; "
            "object-src 'none'",
        )
        super().end_headers()

    def list_directory(self, path):
        # Never render directory listings: information disclosure.
        self.send_error(404, "File not found")
        return None

    def _deny_non_loopback_host(self) -> bool:
        if not _is_trusted_host(self.headers.get("Host", "")):
            body = b'{"error": "Forbidden: non-loopback Host header"}'
            self.send_response(403)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return True
        return False

    def do_GET(self):
        if self._deny_non_loopback_host():
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # Health endpoint
        if path in ("/health", "/api/health"):
            self.send_json(200, {
                "status": "healthy",
                "service": "storefront-catalog",
                "store_name": catalog_data.get("store_name", "YourDigitalSpace"),
                "total_listings": catalog_data.get("total_listings", 10),
                "demographic": catalog_data.get("target_demographic", "55+ Women"),
                "blended_margin": catalog_data.get("portfolio_financials", {}).get("blended_net_margin", 62.6),
                "uptime_seconds": round(time.time() - START_TIME, 2),
                "access": "100% Free & Open-Access (Zero Paywalls)"
            })
            return

        # Full catalog manifest
        if path == "/api/catalog":
            self.send_json(200, catalog_data)
            return

        # Products list
        if path == "/api/products":
            self.send_json(200, {
                "total": len(catalog_data.get("listings", [])),
                "listings": catalog_data.get("listings", []),
                "financials": catalog_data.get("portfolio_financials", {})
            })
            return

        # Ready-to-publish live drafts package
        if path in ("/api/drafts", "/api/live-drafts"):
            drafts_path = ROOT_DIR / "data" / "live_drafts.json"
            if drafts_path.exists():
                try:
                    with open(drafts_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    self.send_json(200, data)
                    return
                except Exception as e:
                    print(f"[WARN] Failed to read live drafts: {e}", file=sys.stderr)
                    self.send_json(500, {"error": "Failed to read live drafts"})
                    return
            self.send_json(404, {"error": "Live drafts not yet compiled"})
            return

        # Specific product payload: /api/payloads/<prod_id>
        if path.startswith("/api/payloads/"):
            raw_id = urllib.parse.unquote(path.replace("/api/payloads/", "", 1)).strip()
            if not _PAYLOAD_ID_RE.match(raw_id):
                self.send_json(404, {"error": f"Payload for '{raw_id[:64]}' not found"})
                return
            clean_id = raw_id[:-5] if raw_id.endswith(".json") else raw_id
            clean_id = clean_id[:-9] if clean_id.endswith("_printify") else clean_id
            # Try finding the file in payloads/ or public/payloads/
            candidates = [
                ROOT_DIR / "payloads" / f"{clean_id}_printify.json",
                PUBLIC_DIR / "payloads" / f"{clean_id}_printify.json",
                ROOT_DIR / "payloads" / f"{raw_id}.json",
                PUBLIC_DIR / "payloads" / f"{raw_id}.json",
                ROOT_DIR / "payloads" / raw_id,
                PUBLIC_DIR / "payloads" / raw_id,
                ROOT_DIR / "payloads" / f"{clean_id}.json",
                PUBLIC_DIR / "payloads" / f"{clean_id}.json",
            ]
            for c in candidates:
                if c.exists() and c.is_file():
                    try:
                        with open(c, "r", encoding="utf-8") as pf:
                            data = json.load(pf)
                        self.send_json(200, data)
                        return
                    except Exception as e:
                        print(f"[WARN] Failed to read payload {c}: {e}", file=sys.stderr)
                        self.send_json(500, {"error": "Failed to read payload"})
                        return

            self.send_json(404, {"error": f"Payload for '{raw_id}' not found"})
            return

        # Otherwise serve static files from public/
        super().do_GET()

    def send_json(self, status_code, data):
        payload = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", _cors_origin(self))
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_OPTIONS(self):
        if self._deny_non_loopback_host():
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", _cors_origin(self))
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):
        # Concise logging (never crash on unexpected args).
        try:
            first = str(args[0]) if args else ""
        except Exception:
            first = ""
        if "- -" in first or "200" in first:
            return
        sys.stderr.write(f"[{self.log_date_time_string()}] {first}\n")

def run(host="127.0.0.1", port=8143):
    server_address = (host, port)
    httpd = HTTPServer(server_address, SovereignCatalogHandler)
    print(f"✦ YourDigitalSpace Sovereign Catalog running on http://{host}:{port}")
    print(f"  Health endpoint: http://{host}:{port}/health")
    print(f"  Catalog API:     http://{host}:{port}/api/catalog")
    print(f"  Products API:    http://{host}:{port}/api/products")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping catalog daemon...")
        httpd.server_close()


def status_payload(port=8143):
    return {
        "service": "storefront-catalog",
        "version": "2.5.0",
        "status": "ready",
        "store_name": catalog_data.get("store_name", "YourDigitalSpace"),
        "default_port": port,
        "local_url": f"http://127.0.0.1:{port}",
        "total_listings": catalog_data.get("total_listings", 10),
        "blended_margin": catalog_data.get("portfolio_financials", {}).get("blended_net_margin", 62.6),
    }


if __name__ == "__main__":
    import argparse
    default_port = int(os.environ.get("PORT", 8143))
    parser = argparse.ArgumentParser(description="YourDigitalSpace POD Showcase Daemon & CLI")
    parser.add_argument("--version", action="version", version="storefront-catalog 2.5.0")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=default_port, help="Port to bind (default: 8143)")
    parser.add_argument("--status", action="store_true", help="Print catalog status and exit")
    parser.add_argument("--json", action="store_true", help="Print JSON catalog summary and exit")
    args = parser.parse_args()
    if args.status or args.json:
        payload = status_payload(args.port)
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"storefront-catalog v{payload['version']} | {payload['store_name']} | {payload['total_listings']} listings | Blended margin: {payload['blended_margin']}% | Port: {payload['default_port']}")
        sys.exit(0)
    run(host=args.host, port=args.port)
