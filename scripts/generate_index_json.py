"""Generate a compact index.json manifest for xx/brands and xx/stores.

Maps normalized brand/store slugs to preferred relative paths in the repository,
preferring `.svg` over `.png` over `.jpg`/`.jpeg` when multiple formats exist,
and optionally recording raster fallbacks (`raster.brands`, `raster.stores`) for
clients that cannot render SVG directly.

Usage:
    python3 scripts/generate_index_json.py --output index.json
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

EXT_PRIORITY = {
    ".svg": 0,
    ".png": 1,
    ".webp": 2,
    ".jpg": 3,
    ".jpeg": 4,
    ".gif": 5,
}
RASTER_EXTS = {".png", ".webp", ".jpg", ".jpeg"}


def slugify(value: str) -> str:
    """Normalize a tag or filename stem using the repository's Django-style slugify rule."""
    normalized = (
        unicodedata.normalize("NFKD", str(value))
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )
    normalized = re.sub(r"['’`]", "", normalized)
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized)
    normalized = re.sub(r"-+", "-", normalized)
    return normalized.strip("-")


def _sort_key(path: Path, root: Path) -> tuple[int, str]:
    ext_rank = EXT_PRIORITY.get(path.suffix.lower(), 99)
    rel = path.relative_to(root).as_posix()
    return (ext_rank, rel)


def scan_category(category_dir: Path, repo_root: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Scan one asset directory (e.g. `xx/brands`) and return `(primary_map, raster_map)`."""
    grouped: dict[str, list[Path]] = {}
    if not category_dir.exists():
        return {}, {}

    for path in category_dir.rglob("*"):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() not in EXT_PRIORITY:
            continue
        slug = slugify(path.stem)
        if not slug:
            continue
        grouped.setdefault(slug, []).append(path)

    primary: dict[str, str] = {}
    raster: dict[str, str] = {}
    for slug in sorted(grouped):
        candidates = sorted(grouped[slug], key=lambda p: _sort_key(p, repo_root))
        chosen = candidates[0]
        primary[slug] = chosen.relative_to(repo_root).as_posix()
        if chosen.suffix.lower() == ".svg":
            raster_candidates = [c for c in candidates if c.suffix.lower() in RASTER_EXTS]
            if raster_candidates:
                raster[slug] = raster_candidates[0].relative_to(repo_root).as_posix()
    return primary, raster


def build_manifest(repo_root: Path) -> dict[str, object]:
    """Build the complete `index.json` manifest dictionary."""
    brands, brands_raster = scan_category(repo_root / "xx" / "brands", repo_root)
    stores, stores_raster = scan_category(repo_root / "xx" / "stores", repo_root)
    return {
        "version": 1,
        "brands": brands,
        "stores": stores,
        "raster": {
            "brands": brands_raster,
            "stores": stores_raster,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate compact brand/store index.json manifest")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=Path("index.json"))
    args = parser.parse_args(argv)

    manifest = build_manifest(args.root.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(manifest, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
