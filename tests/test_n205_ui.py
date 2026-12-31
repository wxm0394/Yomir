# -*- coding: utf-8 -*-
"""test_n205_ui.py — N205: UI 硬伤修复六件（返り点位置ほか）の前端源码回帰テスト。

test_n203_trust.py 同様のテキスト断言スタイル（エンジン不触碰・純前端源码読み）。
誤字（U+4FAF+U+6587）は chr() 組み立てで断言する（テストソース自体が全仓 grep に引っかからないため）。
"""
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

APP = os.path.join(ROOT, "frontend", "src", "App.tsx")
CSS = os.path.join(ROOT, "frontend", "src", "App.css")


def _read(path):
    if not os.path.isfile(path):
        pytest.skip("前端源码不在当前检出里")
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_ruby_position_under_in_css():
    """App.css: ruby-position: under は .vertical ruby 容器に置く（N206）。

    N205 では rt 側に書いたが、CSS Ruby 仕様では ruby-position は ruby 容器に
    適用されるプロパティで、rt に書くと Chrome は無視する（返り点が右側のまま）。
    """
    src = _read(CSS)
    i = src.find(".vertical ruby rt")
    assert i >= 0, ".vertical ruby rt 規則が見つからない"
    j = src.find("}", i)
    assert "ruby-position" not in src[i:j], "rt 規則内に ruby-position が残っている"
    k = src.find(".vertical ruby {")
    assert k >= 0, ".vertical ruby 容器規則が見つからない"
    e = src.find("}", k)
    assert "ruby-position: under" in src[k:e], "容器規則に ruby-position: under が無い"
    assert "ruby-position: over" not in src, "ruby-position: over が残っている"


def test_kana_note_typo_fixed():
    """App.tsx: KANA_NOTE の誤字（U+4FAF+U+6587）が「候文」に直っている。"""
    src = _read(APP)
    hou = chr(0x4FAF) + chr(0x6587)  # 誤字をコードポイントで組む（grep 対策）
    assert hou not in src, "誤字「%s」が残っている" % hou
    assert "候文" in src, "正字「候文」が見つからない"


def test_modern_pre_placeholder_conditional():
    """App.tsx: 現代語訳 pre の className が写死でなく result 有無で切替。"""
    src = _read(APP)
    assert '<pre className="placeholder">{result?.modern' not in src, "写死 placeholder が残っている"
    assert "result?.modern ? undefined : 'placeholder'" in src, "条件付き className が無い"


def test_copy_success_uses_notice():
    """App.tsx: コピー成功は notice state へ（errMsg の赤字スロットを占拠しない）。"""
    src = _read(APP)
    msg = "クリップボードにコピーしました。"
    assert "setNotice" in src, "notice state（setNotice）が無い"
    assert "setErrMsg('" + msg + "')" not in src, "コピー成功がまだ setErrMsg に入っている"
    assert "setNotice('" + msg + "')" in src, "コピー成功の setNotice 呼び出しが無い"


def test_busy_dim_css_and_class():
    """App.css/App.tsx: busy 中の結果区コンテナに busy-dim（薄暗化・操作無効）。"""
    css = _read(CSS)
    src = _read(APP)
    assert ".busy-dim" in css, "App.css に .busy-dim が無い"
    assert "opacity: .45" in css, ".busy-dim の opacity が無い"
    assert "pointer-events: none" in css, ".busy-dim の pointer-events が無い"
    assert "busy-dim" in src, "App.tsx に busy-dim の className が無い"


def test_vertical_blocks_tail_punct_merge():
    """App.tsx: verticalBlocks の末列単一標点トークン併合（集合定数＋判断式）。"""
    src = _read(APP)
    assert "VERTICAL_TAIL_PUNCT" in src, "末列標点集合定数が無い"
    assert "const VERTICAL_TAIL_PUNCT = '。！？」』）】…・，、；：'" in src, "標点集合の内容が変わった"
    assert "VERTICAL_TAIL_PUNCT.includes(" in src, "末列標点の判断式が無い"
