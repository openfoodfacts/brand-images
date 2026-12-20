"""Unit tests for scripts/generate_index_json.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from generate_index_json import build_manifest, main, slugify


def test_slugify_matches_brand_images_conventions() -> None:
    assert slugify("Nutella") == "nutella"
    assert slugify("L'Oréal") == "loreal"
    assert slugify("&pizza") == "pizza"
    assert slugify("7-Up-2") == "7-up-2"


def test_build_manifest_prefers_svg_and_records_raster_fallback(tmp_path: Path) -> None:
    brands = tmp_path / "xx" / "brands"
    stores = tmp_path / "xx" / "stores"
    brands.mkdir(parents=True)
    stores.mkdir(parents=True)

    (brands / "Nutella.jpg").write_bytes(b"jpg")
    (brands / "Nutella.png").write_bytes(b"png")
    (brands / "Nutella.svg").write_bytes(b"<svg/>")
    (brands / "1664.jpg").write_bytes(b"jpg")
    (stores / "Carrefour.png").write_bytes(b"png")
    (stores / "Carrefour.svg").write_bytes(b"<svg/>")
    (stores / "10-11.png").write_bytes(b"png")

    manifest = build_manifest(tmp_path)
    assert manifest["brands"]["nutella"] == "xx/brands/Nutella.svg"
    assert manifest["brands"]["1664"] == "xx/brands/1664.jpg"
    assert manifest["stores"]["carrefour"] == "xx/stores/Carrefour.svg"
    assert manifest["stores"]["10-11"] == "xx/stores/10-11.png"
    assert manifest["raster"]["brands"]["nutella"] == "xx/brands/Nutella.png"
    assert manifest["raster"]["stores"]["carrefour"] == "xx/stores/Carrefour.png"
    assert "1664" not in manifest["raster"]["brands"]


def test_cli_writes_compact_json(tmp_path: Path) -> None:
    brands = tmp_path / "xx" / "brands"
    brands.mkdir(parents=True)
    (brands / "Aldi.svg").write_bytes(b"<svg/>")
    out = tmp_path / "docs" / "index.json"

    rc = main(["--root", str(tmp_path), "--output", str(out)])
    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["version"] == 1
    assert payload["brands"] == {"aldi": "xx/brands/Aldi.svg"}
