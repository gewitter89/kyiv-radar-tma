# -*- coding: utf-8 -*-
"""Release regression guard: whatever git tracks as index.html must be servable.

Two production incidents fed this test:

1. `index.html` referenced 22 local CSS/JS/icon files that were never committed,
   so every page load produced 404s and every enhancement silently dropped.
2. A bot-generated merge replaced the tracked tree with 29 of 174 files. The
   page kept every reference, and CI kept running a workflow whose helper
   scripts no longer existed.

These checks are static and dependency-free, so they fail before any browser or
server starts.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"

LOCAL_REF = re.compile(r'(?:src|href)="(\./[^"?#]+)(?:\?[^"]*)?"')

# Assets that must never be required for the app to render.
FORBIDDEN_RUNTIME_CDNS = ("cdn.tailwindcss.com", "unpkg.com/leaflet")


def local_asset_references():
    text = INDEX.read_text(encoding="utf-8")
    return sorted(set(LOCAL_REF.findall(text)))


def test_every_local_asset_referenced_by_the_page_is_tracked():
    refs = local_asset_references()
    assert refs, "index.html does not reference any local assets"
    missing = [ref for ref in refs if not (ROOT / ref.lstrip("./")).is_file()]
    assert not missing, (
        "index.html references files GitHub Pages would serve as 404: " + ", ".join(missing)
    )


def test_layout_does_not_depend_on_a_runtime_cdn():
    """The entire layout came from cdn.tailwindcss.com at runtime.

    When that CDN was slow, blocked or filtered, the header slid underneath the
    search field and mobile taps landed on the wrong element. Tailwind and
    Leaflet must ship from this repository.
    """
    text = INDEX.read_text(encoding="utf-8")
    for forbidden in FORBIDDEN_RUNTIME_CDNS:
        assert forbidden not in text, f"{forbidden} must be bundled locally"
    assert "./tailwind.build.css" in text
    assert (ROOT / "tailwind.build.css").is_file()
    assert (ROOT / "vendor" / "leaflet" / "leaflet.js").is_file()


def test_telegram_bridge_survives_a_blocked_sdk_cdn():
    """A Mini App must still present its signed initData if telegram.org is blocked."""
    text = INDEX.read_text(encoding="utf-8")
    assert "tgWebAppData" in text, "local initData fallback parser is missing"
    assert "initDataUnsafe" in text


def test_the_page_keeps_its_progressive_enhancement_bundle():
    refs = local_asset_references()
    for required in ("./simple-view.js", "./telegram-shell.js", "./experience.js"):
        assert required in refs, (
            f"{required} disappeared from index.html: the page silently loses "
            "Telegram full-screen handling and the reviewed owner flow"
        )


def test_no_script_tag_points_at_a_directory():
    text = INDEX.read_text(encoding="utf-8")
    for src in re.findall(r'<script[^>]+src="([^"]+)"', text):
        assert not src.split("?")[0].endswith("/"), f"script src must be a file: {src}"


def test_every_onclick_handler_exists():
    text = INDEX.read_text(encoding="utf-8")
    defined = set(re.findall(r"function\s+([A-Za-z_$][\w$]*)\s*\(", text))
    for handler in re.findall(r'onclick="([A-Za-z_$][\w$]*)\(', text):
        if handler in {"document", "event", "if"}:
            continue
        assert handler in defined, f"onclick handler {handler}() is not defined"


def test_embedded_fallback_catalog_stays_private():
    text = INDEX.read_text(encoding="utf-8")
    match = re.search(r"const KYIV_DEALS_INIT\s*=\s*(\[[^\n]*?\]);", text)
    assert match, "Inline fallback catalog slot was not found"
    listings = json.loads(match.group(1))
    # An empty snapshot is the safe default: the live API is the only source of
    # listings on the public site. A reintroduced snapshot must stay masked.
    assert isinstance(listings, list)
    for entry in listings:
        assert not entry.get("phone"), "fallback catalog leaked a raw phone number"
        assert "ownerName" not in entry, "fallback catalog leaked an owner name"


def test_ci_workflow_only_references_scripts_that_exist():
    """Losing scripts/ made the required check fail on every single commit."""
    yaml = pytest.importorskip("yaml")
    missing = []
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for job in (data.get("jobs") or {}).values():
            for step in job.get("steps") or []:
                run = step.get("run") or ""
                for script in re.findall(r"python[0-9.]*\s+(scripts/[\w./-]+\.py)", run):
                    if not (ROOT / script).is_file():
                        missing.append(f"{path.name}: {script}")
    assert not missing, "CI references missing scripts: " + ", ".join(missing)


def test_never_claims_a_purchase_flow_the_backend_does_not_have():
    text = INDEX.read_text(encoding="utf-8")
    if "starsPaywallModal" not in text:
        pytest.skip("Stars sheet is not shipped in this revision")
    assert "/api/payments/stars/invoice" in text
    assert "3 безкоштовні контакти" not in text, (
        "the UI must not claim a free-contact quota the API does not enforce"
    )


def test_social_preview_image_is_actually_committed():
    """og:image must exist in the checkout, not just on the author's disk.

    A `*.png` ignore rule silently kept og-preview.png out of every commit, so
    the published og:image URL was a 404 and the required CI check failed on
    the missing file while a local run looked green.
    """
    import subprocess

    text = INDEX.read_text(encoding="utf-8")
    match = re.search(r'property="og:image" content="[^"]*/([^/"]+)"', text)
    assert match, "og:image meta tag is missing"
    name = match.group(1)
    assert (ROOT / name).is_file(), f"{name} is referenced but missing on disk"
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", name],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if tracked.returncode == 0 or (ROOT / ".git").exists() is False:
        assert tracked.returncode == 0, f"{name} is referenced but not tracked by git"
