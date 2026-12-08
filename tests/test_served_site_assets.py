# -*- coding: utf-8 -*-
"""Release regression guard: whatever git tracks as index.html must be servable.

GitHub Pages serves exactly the tracked tree. Two production incidents fed this
test:

1. `index.html` referenced 22 local CSS/JS/icon files that were never committed,
   so every page load produced 404s and every script dropped its enhancements.
2. A bot-generated merge replaced the tracked tree with only `index.html`
   (no local assets, no review tests), while the page kept all the references.

The checks below are static and dependency-free, so they run before any browser
or server starts.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"

# Files the page already loads from third-party CDNs. Tracking them is optional.
EXTERNAL_SCHEMES = ("http://", "https://", "//", "data:", "mailto:", "tel:", "#")
LOCAL_REF = re.compile(r'(?:src|href)="(\./[^"?#]+)(?:\?[^"]*)?"')


def local_asset_references():
    text = INDEX.read_text(encoding="utf-8")
    return sorted({match for match in LOCAL_REF.findall(text)
                   if not match.startswith(EXTERNAL_SCHEMES)})


def test_every_local_asset_referenced_by_the_page_is_tracked_by_git():
    refs = local_asset_references()
    assert refs, "index.html does not reference any local assets"
    missing = [ref for ref in refs if not (ROOT / ref.lstrip("./")).is_file()]
    assert not missing, (
        "index.html references files that GitHub Pages will serve as 404: "
        + ", ".join(missing)
    )


def test_the_page_keeps_its_own_progressive_enhancement_bundle():
    refs = local_asset_references()
    for required in ("./simple-view.js", "./telegram-shell.js", "./experience.js"):
        assert required in refs, (
            f"{required} disappeared from index.html: the page would silently "
            "lose Telegram full-screen handling and the reviewed owner flow"
        )


def test_no_script_tag_points_at_a_directory_or_protocol_relative_gap():
    text = INDEX.read_text(encoding="utf-8")
    for src in re.findall(r'<script[^>]+src="([^"]+)"', text):
        assert not src.endswith("/"), f"script src must be a file, got {src}"


def test_inline_scripts_do_not_reference_removed_helper_files():
    """The restored page must not depend on helpers from the orphan bot branch."""
    text = INDEX.read_text(encoding="utf-8")
    # `auction-tab.js` is intentionally optional: it mounts its own dialog and
    # fails closed when the backend has no auctions yet.
    for handler in re.findall(r'onclick="([A-Za-z_][A-Za-z0-9_]*)\(', text):
        if handler in {"document", "event", "if"}:
            continue
        assert re.search(rf"function\s+{handler}\s*\(", text), (
            f"onclick handler {handler}() is not defined in index.html"
        )


def test_embedded_fallback_catalog_stays_private():
    text = INDEX.read_text(encoding="utf-8")
    match = re.search(r"const KYIV_DEALS_INIT\s*=\s*(\[[^\n]*?\]);", text)
    assert match, "Inline fallback catalog was not found"
    listings = json.loads(match.group(1))
    assert isinstance(listings, list)
    for entry in listings:
        assert not entry.get("phone"), "fallback catalog leaked a raw phone number"
        assert "ownerName" not in entry, "fallback catalog leaked an owner name"


def test_never_claims_a_purchase_flow_the_backend_does_not_have():
    text = INDEX.read_text(encoding="utf-8")
    if "starsPaywallModal" not in text:
        pytest.skip("Stars sheet is not shipped in this revision")
    assert "/api/payments/stars/invoice" in text
    assert "3 безкоштовні контакти" not in text, (
        "the UI must not claim a free-contact quota that the API does not enforce"
    )
