#!/usr/bin/env python3
"""Build the production dist/ directory from the checked-in source assets."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

if DIST.exists():
    shutil.rmtree(DIST)

for sub in ("data", "images/full", "images/thumb"):
    (DIST / sub).mkdir(parents=True, exist_ok=True)

for name in ("index.html", "styles.css", "app.js", "favicon.svg", "_headers"):
    shutil.copy2(ROOT / name, DIST / name)

for name in ("wallpapers.js", "i18n.js"):
    shutil.copy2(ROOT / "data" / name, DIST / "data" / name)

for folder in ("full", "thumb"):
    for src in sorted((ROOT / "images" / folder).glob("*.jpg")):
        shutil.copy2(src, DIST / "images" / folder / src.name)

count = sum(1 for p in DIST.rglob("*") if p.is_file())
print("built dist with %d files" % count)
