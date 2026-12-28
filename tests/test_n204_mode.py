# -*- coding: utf-8 -*-
"""test_n204_mode.py — N204 手動モード指定（auto / kanbun / hentai / kana）

背景：自動分流（kana 假名占比・候文闸・hentai 特征分）が誤るとき、ユーザーが
モードを手動指定して再実行できるようにする（N204）。既定の auto は従来の自動
判定と完全同一挙動。detect_text_type / detect_soro_bun / detect_hentai_kanbun
の本体・閾値、配額・落库・LLM 提示詞は一切変更しない。

夹具・mock 形状は test_night170_hentai.py の現成物を使う（新規に作らない）。

ケース（5 例）：
1. mode="hentai"＋普通の漢文（論語・学而）→ text_type="hentai"、
   kakikudashi=原文、note に「指定されたため」。
2. mode="kanbun"＋hentai 阳性样本（night170 校准集・古事记冒頭）→
   text_type="kanbun"、kaeriten 非空（引擎直行）。
3. mode="kana"＋純漢文 → text_type="kana"、kakikudashi=原文。
4. mode="bogus" → 400「モード指定が不正です。」。
5. mode 未指定（auto）＋学而 → 従来どおり text_type="kanbun"。
"""
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import llm  # noqa: E402
from backend.main import app, detect_hentai_kanbun  # noqa: E402

# night170 校准集と同一の样本
LUNYU = "學而時習之、不亦說乎。有朋自遠方來、不亦樂乎。人不知而不慍、不亦君子乎。"
KOJIKI_OPENING = "天地初發之時、於高天原成神名、天之御中主神。次高御產巢日神。次神產巢日神。此三柱神者、並獨神成坐而、隱身也。"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _reset_llm_guardrail():
    llm.reset_daily_guardrail()
    yield


def test_mode_hentai_forced_on_plain_kanbun(client):
    """auto なら引擎直行の普通の漢文を、mode="hentai" で降級直出へ。"""
    assert not detect_hentai_kanbun(LUNYU)
    with (
        mock.patch("backend.main.llm.modern_translate", return_value="mock modern") as mt,
        mock.patch("backend.main.llm.glossary", return_value=[]) as gl,
    ):
        r = client.post("/api/kundoku", json={"text": LUNYU, "mode": "hentai"})
    assert r.status_code == 200
    body = r.json()
    assert body["text_type"] == "hentai"
    assert body["kakikudashi"] == LUNYU
    assert body["kaeriten_text"] == ""
    assert "指定されたため" in body["note"]
    mt.assert_called_once()
    assert mt.call_args.kwargs["input_mode"] == "hentai"
    gl.assert_called_once()
    assert gl.call_args.kwargs["input_mode"] == "hentai"


def test_mode_kanbun_forced_on_hentai_sample(client):
    """hentai 阳性样本を mode="kanbun" で引擎へ強制進入（kaeriten 非空）。"""
    assert detect_hentai_kanbun(KOJIKI_OPENING)
    r = client.post("/api/kundoku", json={"text": KOJIKI_OPENING, "mode": "kanbun"})
    assert r.status_code == 200
    body = r.json()
    assert body["text_type"] == "kanbun"
    assert body["kaeriten_text"] != ""


def test_mode_kana_forced_on_plain_kanbun(client):
    """純漢文を mode="kana" で kana 経路へ強制（原文直出＋現代語訳＋語釈）。"""
    with (
        mock.patch("backend.main.llm.modern_translate", return_value="mock modern") as mt,
        mock.patch("backend.main.llm.glossary", return_value=[]) as gl,
    ):
        r = client.post("/api/kundoku", json={"text": LUNYU, "mode": "kana"})
    assert r.status_code == 200
    body = r.json()
    assert body["text_type"] == "kana"
    assert body["kakikudashi"] == LUNYU
    assert body["kaeriten_text"] == ""
    mt.assert_called_once()
    assert mt.call_args.kwargs["input_mode"] == "kana"
    gl.assert_called_once()
    assert gl.call_args.kwargs["input_mode"] == "kana"


def test_mode_invalid_returns_400(client):
    """許可値以外の mode は 400（detail は任務書指定文案）。"""
    r = client.post("/api/kundoku", json={"text": LUNYU, "mode": "bogus"})
    assert r.status_code == 400
    assert r.json()["detail"] == "モード指定が不正です。"


def test_mode_default_auto_unchanged(client):
    """mode を省略（auto）すれば従来どおりの分流：学而 → text_type="kanbun"。"""
    r = client.post("/api/kundoku", json={"text": LUNYU})
    assert r.status_code == 200
    body = r.json()
    assert body["text_type"] == "kanbun"

