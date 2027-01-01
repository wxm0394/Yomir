# -*- coding: utf-8 -*-
"""N210: favicon（訓・深棕金）の純ファイル断言。

サービスは起動しない。frontend/public/favicon.svg（新規）と
frontend/index.html の icon link をファイル読みで検証する。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAVICON = ROOT / "frontend" / "public" / "favicon.svg"
INDEX = ROOT / "frontend" / "index.html"


def test_favicon_svg_exists():
    assert FAVICON.is_file(), "frontend/public/favicon.svg が無い"


def test_favicon_svg_contains_kun_and_viewbox():
    src = FAVICON.read_text(encoding="utf-8")
    assert "訓" in src
    assert 'viewBox="0 0 64 64"' in src


def test_index_html_has_icon_link():
    src = INDEX.read_text(encoding="utf-8")
    assert 'rel="icon"' in src
    assert 'href="/favicon.svg"' in src
