#!/usr/bin/env python3
"""Make existing generated HTML host-agnostic: path-only canonicals + sites.js bootstrap."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APEX = re.compile(r"https?://(?:www\.)?kakobuyqcsheets\.com", re.I)
BOOT_OLD = re.compile(
    r'\["data\.js\?v=\d+",\s*"catalog\.js\?v=\d+",\s*"ui\.js\?v=\d+",\s*"pages\.js\?v=\d+"\]'
)
BOOT_NEW = '["sites.js?v=1", "data.js?v=17", "catalog.js?v=7", "ui.js?v=17", "pages.js?v=17"]'


def path_only(url: str) -> str:
    u = APEX.sub("", url)
    if not u.startswith("/"):
        u = "/" + u.lstrip("/")
    return u


def transform(text: str) -> tuple[str, bool]:
    original = text
    # canonical href
    text = re.sub(
        r'(<link\s+rel="canonical"\s+href=")https?://(?:www\.)?kakobuyqcsheets\.com([^"]*)(")',
        lambda m: m.group(1) + path_only(m.group(2) or "/") + m.group(3),
        text,
        flags=re.I,
    )
    # og:url
    text = re.sub(
        r'(<meta\s+property="og:url"\s+content=")https?://(?:www\.)?kakobuyqcsheets\.com([^"]*)(")',
        lambda m: m.group(1) + path_only(m.group(2) or "/") + m.group(3),
        text,
        flags=re.I,
    )
    # og:image logo → path
    text = re.sub(
        r'(<meta\s+property="og:image"\s+content=")https?://(?:www\.)?kakobuyqcsheets\.com(/img/[^"]+)(")',
        r"\1\2\3",
        text,
        flags=re.I,
    )
    # JSON-LD / leftover absolute apex → path
    if "application/ld+json" in text or "kakobuyqcsheets.com" in text:

        def _apex_to_path(m: re.Match[str]) -> str:
            # Keep only the path that followed the origin in the original string —
            # look ahead is unavailable; caller replaces origin only.
            return ""

        # Replace origin; if that leaves a quoted empty URL, use "/"
        text = APEX.sub("", text)
        text = text.replace('href=""', 'href="/"').replace('content=""', 'content="/"')
        text = text.replace('"url": ""', '"url": "/"').replace('"url":""', '"url":"/"')

    if "sites.js?" not in text and BOOT_OLD.search(text):
        text = BOOT_OLD.sub(BOOT_NEW, text, count=1)

    return text, text != original


def main() -> None:
    changed = 0
    scanned = 0
    for path in ROOT.rglob("*.html"):
        rel = path.as_posix()
        if any(p in path.parts for p in (".git", "node_modules", "qc")):
            continue
        scanned += 1
        raw = path.read_text(encoding="utf-8", errors="ignore")
        if "kakobuyqcsheets.com" not in raw and "sites.js?" in raw:
            continue
        if "kakobuyqcsheets.com" not in raw and '["data.js' not in raw:
            continue
        new, did = transform(raw)
        if did:
            path.write_text(new, encoding="utf-8")
            changed += 1
    print(f"scanned={scanned} changed={changed}")


if __name__ == "__main__":
    main()
