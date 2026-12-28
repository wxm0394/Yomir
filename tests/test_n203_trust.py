# -*- coding: utf-8 -*-
"""test_n203_trust.py — N203: TrustPage（精度と限界について）の文案と配線の回帰テスト。

frontend/src/legal.tsx に TrustPage を追加した（N203 任务书の文案を逐字掲載）。
关键句が欠けたら fail、App.tsx の 'trust' 配線と既有 legal 文案の残存を锁す。
写法は test_lifespan_migration.py の前端源码読み断言に倣う。
"""
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LEGAL = os.path.join(ROOT, "frontend", "src", "legal.tsx")
APP = os.path.join(ROOT, "frontend", "src", "App.tsx")


def _read(path):
    if not os.path.isfile(path):
        pytest.skip("前端源码不在当前检出里")
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_trustpage_export_and_key_phrases():
    """legal.tsx: TrustPage 导出と文案关键句（任务书指定 5 句）が各 1 以上。"""
    src = _read(LEGAL)
    assert "export function TrustPage()" in src, "TrustPage 导出が消えた"
    for needle in [
        "精度と限界について",
        "2,559 語",
        "ndlkotenocr-lite",
        "未公刊の史料",
        "support@kundokucho.com",
    ]:
        assert needle in src, "TrustPage 文案から「%s」が欠けた" % needle


def test_app_wires_trust_and_keeps_existing_legal():
    """App.tsx: 'trust' 配線と「精度と限界」ボタンがあり、既有 legal 文案を消していない。"""
    src = _read(APP)
    assert "'trust'" in src, "legalView の 'trust' 配線が消えた"
    assert ">精度と限界</button>" in src, "页脚「精度と限界」ボタンが消えた"
    assert "プライバシーポリシー" in src, "既有「プライバシーポリシー」文案が消えた"
    assert "利用規約" in src, "既有「利用規約」文案が消えた"
