<div align="center">
  <img src="assets/hero-banner.svg" alt="YourDigitalSpace POD Showcase Banner" width="100%" />
</div>

<div align="center">

# storefront-catalog

10 Etsy print-on-demand listings with 300 DPI canvases, mockups, SEO tags, Printify payloads, and a local catalog server.

[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](https://github.com/1nc0gn30/storefront-catalog/blob/main/LICENSE)
[![Python 3](https://img.shields.io/badge/python-3.x-blue?style=flat-square)](server.py)
[![Version 2.6.0](https://img.shields.io/badge/version-2.6.0-informational?style=flat-square)](https://github.com/1nc0gn30/storefront-catalog)
[![Tests](https://img.shields.io/badge/tests-pytest-yellow?style=flat-square)](tests/test_catalog.py)

| 10 listings (2 apparel · 2 mugs · 2 totes · 2 wall art · 2 craft) | $203.41 basket retail |
|---|---|
| $127.41 combined net profit | 62.6% blended net margin |

</div>

## 30-Second Quickstart

```bash
git clone https://github.com/1nc0gn30/storefront-catalog.git
cd storefront-catalog
python3 server.py --port 8143
```

```bash
curl -s http://127.0.0.1:8143/health
curl -s http://127.0.0.1:8143/api/products
curl -s http://127.0.0.1:8143/api/payloads/prod-01-grandma-garden-sweatshirt
```

Rebuild the showcase page from the manifest:

```bash
python3 build_showcase.py
```

## What It Does

`storefront-catalog` holds the `YourDigitalSpace` Etsy print-on-demand storefront: 10 listings aimed at botanical, gardening, songbird, tote, digital wall art, and quilting/embroidery buyers. Each listing ships with a 300 DPI master print canvas (`assets/canvases/`), a lifestyle mockup (`assets/mockups/`), 13 SEO tags of at most 20 characters each, an Etsy title of at most 140 characters, and a Printify v1 fulfillment payload (`payloads/`). `server.py` is a zero-dependency HTTP daemon on `127.0.0.1:8143` that serves the static showcase (`public/index.html`) and a JSON API over the manifest (`catalog_manifest.json`) and the ready-to-publish draft bundle (`data/live_drafts.json`).

- Repository: `https://github.com/1nc0gn30/storefront-catalog`
- Zoth Studio v2 dossier: `https://zoth.nullai.tech/tools/storefront-catalog`
- Local workstation: `http://127.0.0.1:8143`
- Version: `2.6.0`

### Portfolio Summary

| Metric | Value |
| :--- | :--- |
| **Total Master Listings** | `10` (2 Apparel, 2 Mugs, 2 Totes, 2 Wall Art Packs, 2 Craft Patterns) |
| **Combined Basket Retail** | `$203.41` |
| **Combined Production COGS** | `$52.20` |
| **Combined Net Profit** | `$127.41` |
| **Blended Net Margin** | `62.6%` |

Automated tests check title length (`<=140` chars), 13 unique tags (`<=20` chars each), positive net profit per listing (`retail_price - production_cost - marketplace_fees == net_profit`), matching Printify variant retail prices in cents, and that every referenced canvas, mockup, and payload file exists.

## Architecture

```mermaid
flowchart LR
    Browser["Browser\npublic/index.html"] --> Server["server.py\n127.0.0.1:8143"]
    Server --> Manifest["catalog_manifest.json\n10 listings + financials"]
    Server --> Drafts["data/live_drafts.json\n/api/drafts"]
    Server --> Payloads["payloads/*_printify.json\n/api/payloads/<id>"]
    Manifest --> Showcase["build_showcase.py\npublic/index.html"]
    Manifest --> Tests["pytest tests/\nlimits, fees, assets"]
```

The showcase page (`public/index.html`) renders the listings as a filterable card grid (categories: apparel, mugs, totes, wall_art, crafting) with shareable replay links (`?cat=&q=&orders=`). Cards use a Google Material 3 style layout with Plus Jakarta Sans / Syne from Google Fonts. Payload generation in `build_catalog.py` pairs with the sibling `etsy-connector` Model Context Protocol server when regenerating canvases from source.

## CLI & API

| Command / Request | Effect |
| :--- | :--- |
| `./bin/storefront-catalog --help` | List CLI flags |
| `./bin/storefront-catalog --version` | Print `storefront-catalog 2.6.0` |
| `./bin/storefront-catalog --status` | Print one-line catalog status and exit |
| `./bin/storefront-catalog --json` | Print JSON catalog summary and exit |
| `python3 server.py --host 127.0.0.1 --port 8143` | Bind a custom host or port (`PORT` env also read) |
| `./bin/storefront-catalog-tui --json` | Print TUI telemetry as JSON and exit |
| `./bin/storefront-catalog-tui --benchmark` | Run the latency benchmark |
| `./bin/storefront-catalog-tui --frames N` | Render N TUI frames (default 18) |
| `GET /health` (`/api/health`) | Service health, store name, listing count, blended margin, uptime |
| `GET /api/catalog` | Full `catalog_manifest.json` payload |
| `GET /api/products` | Listings array with 13/13 SEO tags and portfolio financials |
| `GET /api/drafts` (`/api/live-drafts`) | Compiled `data/live_drafts.json` bundle |
| `GET /api/payloads/<product_id>` | Printify v1 JSON payload for one product ID |

On ZothOS v3.4.0, `storefront-catalog` and `storefront-catalog-tui` integrate with Zoth Studio v2 (`https://zoth.nullai.tech/tools/storefront-catalog`).

## Repository Tree

<details>
<summary>Click to expand</summary>

```
storefront-catalog/
├── server.py                              # Zero-dependency HTTP daemon & CLI on 127.0.0.1:8143
├── build_catalog.py                       # Synthesizes canvases, mockups, manifest & Printify JSONs
├── build_showcase.py                      # Compiles public/index.html from catalog_manifest.json
├── catalog_manifest.json                  # Canonical 10-product manifest & portfolio financials
├── assets/
│   ├── hero-banner.svg                    # Showcase banner (rendered at top of this file)
│   ├── canvases/                          # 300 DPI master print PNG canvases (10 items)
│   └── mockups/                           # Product lifestyle JPEG mockups (10 items)
├── payloads/                              # Printify v1 API fulfillment JSON payloads (10 items)
├── data/live_drafts.json                  # Ready-to-publish draft bundle
├── bin/
│   ├── storefront-catalog                 # CLI wrapper for server.py
│   └── storefront-catalog-tui             # ZothOS v3.4.0 Unicode U+2800 Braille TUI
├── public/                                # Open-access showcase web app & static payload mirror
└── tests/                                 # pytest suites: catalog limits, endpoints, guards, replay links
```

</details>

## Testing & Verification

```bash
python3 -m pytest -q tests/
```

- `tests/test_catalog.py` — 10-item manifest integrity and unique IDs; Etsy `<=140`-character titles and `<=13` unique `<=20`-character tags; fee arithmetic (`retail_price - production_cost - marketplace_fees == net_profit`); canvas, mockup, and payload files exist with matching retail cent prices.
- `tests/test_server_endpoints.py` — `/health`, `/api/catalog`, `/api/products`, `/api/payloads/<id>` return 10 listings and a `62.6` blended margin.
- `tests/test_http_guards.py` — loopback host checks, origin checks, payload-ID traversal rejection, and security headers.
- `tests/test_replay_links.py` — replay-link wiring, category allowlist, and version pins in `public/index.html`.

## Support

This catalog and showcase are free and open-source with no paywalls or feature gates.

- Optional support: [Buy Us a Coffee (Stripe)](https://buy.stripe.com/3cIfZg27PdKo2D64Ocfw40X)
- Solana tip address: `GG2eQbVh8ut1BK6j1A2tz7pSySdLpD38BgyEhGcxdXoK` (`solana:GG2eQbVh8ut1BK6j1A2tz7pSySdLpD38BgyEhGcxdXoK`)

## License & Attribution

MIT License — Engineered by **Neal Frazier Tech** (`@1nc0gn30`, [github.com/1nc0gn30/storefront-catalog](https://github.com/1nc0gn30/storefront-catalog)) • [NullAI Platform](https://nullai.tech) • Cataloged in [Zoth Studio](https://zoth.nullai.tech).
