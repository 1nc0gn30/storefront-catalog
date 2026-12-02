"""Tests for Shareable Replay Links (v2.6.0).

Pins the ?cat=&q=&orders= contract between the copy control, the one-shot
applier, the category allowlist + numeric bounds, the direct click wiring
(no new inline handlers), the real control IDs in public/index.html, plus
the 2.6.0 release version pins.
"""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HTML = (REPO / "public" / "index.html").read_text()


def test_share_button_present_and_wired():
    assert 'id="copyReplayLinkBtn"' in HTML
    assert 'aria-label="Copy shareable replay link"' in HTML
    assert "getElementById('copyReplayLinkBtn')" in HTML
    assert "addEventListener('click'" in HTML
    assert 'id="searchInput"' in HTML
    assert 'id="orderSlider"' in HTML
    assert 'id="filterTabs"' in HTML


def test_oneshot_applier():
    assert "function applyReplayFromURL()" in HTML
    assert "function copyReplayLink(" in HTML
    assert "function buildReplayLink()" in HTML
    assert "__replayConsumed" in HTML
    assert "applyReplayFromURL();" in HTML
    assert "renderProducts();" in HTML


def test_values_validated():
    assert "REPLAY_CATS.includes(cat)" in HTML
    assert "'all', 'apparel', 'mugs', 'totes', 'wall_art', 'crafting'" in HTML
    assert "replayOrders(params.get('orders'))" in HTML
    assert ".slice(0, 80)" in HTML
    for cat in ("apparel", "mugs", "totes", "wall_art", "crafting"):
        assert f"filterCadre('{cat}')" in HTML, f"missing category {cat}"


def test_no_new_inline_handlers_for_replay():
    assert HTML.count('id="copyReplayLinkBtn"') == 1
    assert "onclick=\"copyReplayLink" not in HTML
    assert "onclick=\"buildReplayLink" not in HTML
    assert "onclick=\"applyReplayFromURL" not in HTML


def test_version_pinned():
    assert "v2.6.0" in HTML
    assert "v2.5.0 • Day 7 Master" not in HTML
    src = (REPO / "server.py").read_text()
    assert '"version": "2.6.0"' in src
    assert "storefront-catalog 2.6.0" in src
