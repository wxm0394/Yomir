# -*- coding: utf-8 -*-
"""N209: 首页 SEO（meta description/OG・robots.txt・sitemap.xml）の純ファイル断言。

サービスは起動しない。frontend/ 配下の静的ファイルを直接読み込んで断言する。
文案は指定の逐字（「登録なしで使えます」と「整本の古典籍 OCR 取り込みは登録で」の
二層表記を維持——絶対化表現「登録なしで全部使える」は書かない）。
"""

from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "frontend" / "index.html"
ROBOTS = ROOT / "frontend" / "public" / "robots.txt"
SITEMAP = ROOT / "frontend" / "public" / "sitemap.xml"

TITLE = "訓読帖｜漢文を訓読の初稿に"
DESCRIPTION = "漢文・変体漢文・候文を貼るだけで、返り点・書き下し文・現代語訳・語釈の初稿を出す訓読支援ツール。史料の漢文読解と共通テスト漢文対策に。登録なしで使えます。整本の古典籍 OCR 取り込みは登録で。"
OG_DESCRIPTION = "貼って訓読は登録なしで。一冊まるごと取り込みは登録で一冊分。"


def test_index_title_and_meta_description():
    src = INDEX.read_text(encoding="utf-8")
    assert f"<title>{TITLE}</title>" in src
    assert f'<meta name="description" content="{DESCRIPTION}" />' in src
    assert "登録なし" in src


def test_index_og_and_twitter_meta():
    src = INDEX.read_text(encoding="utf-8")
    assert f'<meta property="og:title" content="{TITLE}" />' in src
    assert f'<meta property="og:description" content="{OG_DESCRIPTION}" />' in src
    assert '<meta property="og:type" content="website" />' in src
    assert '<meta property="og:url" content="https://kundokucho.com/" />' in src
    assert '<meta name="twitter:card" content="summary" />' in src


def test_no_absolute_free_claim():
    src = INDEX.read_text(encoding="utf-8")
    # 整本取り込みは登録制。絶対化表現を書いてしまったらこの断言で落とす。
    assert "登録なしで全部使える" not in src
    assert "登録なしで全部" not in src


def test_robots_txt_has_sitemap_line():
    src = ROBOTS.read_text(encoding="utf-8")
    assert "User-agent: *" in src
    assert "Allow: /" in src
    assert "Sitemap: https://kundokucho.com/sitemap.xml" in src


def test_sitemap_xml_lists_top_page():
    src = SITEMAP.read_text(encoding="utf-8")
    assert "kundokucho.com" in src
    root = ET.fromstring(src)
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    assert root.tag == ns + "urlset"
    locs = [e.text for e in root.iter(ns + "loc")]
    assert locs == ["https://kundokucho.com/"]
