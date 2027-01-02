# -*- coding: utf-8 -*-
"""test_n211_prev_request.py — N211 prev_request_id 跨主体/不存在不再拒绝

线上 2027-01-01 审计实锤（同一根因两个 P0）：
  1. 前端把 lastRequestId（旧 guest 主体的 request_id，cookie/IP 变化后主体
     已换）随每次请求发送。漢文分支 N184 预检跨主体 -> 400，前端把所有 400
     映射成「白文が空か…」误报空文本。
  2. kana/hentai 分支落库吞 ValueError 后 request_id=None，而
     KundokuResponse.request_id 是必填 int -> ValidationError 500
     「エラーが発生しました」。

修复口径（backend/main.py）：
  - 三分支共用一次预检（N184 块上移到分流前）：check_prev_request_owner
    失败 -> log warning 一行 + req.prev_request_id 置 None 继续。
  - KundokuResponse.request_id 改 Optional[int] = None：落库失败也能正常
    构造响应（不能 500）。

测试范围（主体切换仿 night184/n162 的 x-test-subject 夹具）：
  1. 跨主体 prev_request_id + 漢文文本 -> 200 且结果正常（不再 400），
     B 的落库记录不指向 A（prev 置 None）。
  2. 跨主体 prev + kana 文本 -> 200（不再 500），request_id 正常落库。
  3. prev_request_id 不存在的 id -> 200（N162 db 层规则：放行）。
  4. KundokuResponse(request_id=None) 构造不崩（不再 ValidationError）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import main as main_mod  # noqa: E402
from backend.main import app, KundokuResponse  # noqa: E402

KANJI_KANBUN = "學而時習之、不亦說乎。"
KANA_TEXT = "けふはよきひなりけり"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def subjects(monkeypatch):
    """重定向主体解析到请求头 x-test-subject，便于跨主体测试（仿 night184/n162）。"""
    orig_main = main_mod.get_client_subject

    def _fake(request):
        raw = request.headers.get("x-test-subject")
        if raw:
            stype, sid = raw.split(":", 1)
            limit = 70000 if stype == "user" else 5000
            return (stype, sid, limit)
        return orig_main(request)

    monkeypatch.setattr(main_mod, "get_client_subject", _fake)
    import backend.auth as auth_mod
    monkeypatch.setattr(auth_mod, "get_client_subject", _fake)
    return None


@pytest.fixture(autouse=True)
def _isolated_llm(monkeypatch):
    """无 key 离线跑（modern 占位 + 词库語釈，不起网络；night184 同款隔离）。"""
    monkeypatch.delenv("KANBUN_LLM_API_KEY", raising=False)
    yield


def test_cross_subject_prev_kanbun_returns_200(client, subjects):
    """跨主体 prev_request_id + 漢文文本 -> 200（N184 旧口径是 400）。"""
    h_a = {"x-test-subject": "guest_ip:n211_kanbun_A"}
    h_b = {"x-test-subject": "guest_ip:n211_kanbun_B"}

    res_a = client.post("/api/kundoku", json={"text": KANJI_KANBUN}, headers=h_a)
    assert res_a.status_code == 200, res_a.text
    rid_a = res_a.json()["request_id"]
    assert rid_a is not None

    res_b = client.post("/api/kundoku", json={
        "text": KANJI_KANBUN,
        "prev_request_id": rid_a,
    }, headers=h_b)
    assert res_b.status_code == 200, res_b.text
    body = res_b.json()
    # 结果正常（不再 400）：引擎分支照常出書き下し文，落库拿到 request_id
    assert body["text_type"] == "kanbun"
    assert body["kakikudashi"].strip()
    assert body["request_id"] is not None
    # B 的落库记录不指向 A（预检失败 -> prev 置 None）
    h = client.get("/api/history?limit=5", headers=h_b).json()["items"]
    assert h[0]["prev_request_id"] is None


def test_cross_subject_prev_kana_returns_200(client, subjects):
    """跨主体 prev + kana 文本 -> 200（N211 旧口径：落库吞 ValueError 后
    request_id=None，KundokuResponse 必填 int 校验 500）。"""
    h_a = {"x-test-subject": "guest_ip:n211_kana_A"}
    h_b = {"x-test-subject": "guest_ip:n211_kana_B"}

    res_a = client.post("/api/kundoku", json={"text": KANJI_KANBUN}, headers=h_a)
    assert res_a.status_code == 200, res_a.text
    rid_a = res_a.json()["request_id"]
    assert rid_a is not None

    res_b = client.post("/api/kundoku", json={
        "text": KANA_TEXT,
        "mode": "kana",
        "prev_request_id": rid_a,
    }, headers=h_b)
    assert res_b.status_code == 200, res_b.text
    body = res_b.json()
    assert body["text_type"] == "kana"
    assert body["kakikudashi"] == KANA_TEXT          # 原文直出（N169 路径）
    assert body["request_id"] is not None            # 落库成功（不再吞成 None）


def test_nonexistent_prev_request_id_returns_200(client, subjects):
    """不存在的 id：db 层两处（check/save）本来就放行（N162 规则），
    预检不再 400，请求照常 200。"""
    h = {"x-test-subject": "guest_ip:n211_nonexist"}
    res = client.post("/api/kundoku", json={
        "text": KANJI_KANBUN,
        "prev_request_id": 999999999,
    }, headers=h)
    assert res.status_code == 200, res.text
    assert res.json()["request_id"] is not None


def test_kundoku_response_accepts_request_id_none():
    """KundokuResponse.request_id 改 Optional[int] = None：
    落库失败（request_id=None）也能构造响应，不再 ValidationError 500。"""
    resp = KundokuResponse(
        hakubun="學而時習之",
        kaeriten_text="",
        kaeriten_text_raw="",
        kakikudashi="学びて時に習う",
        modern="",
        glossary=[],
        request_id=None,
    )
    assert resp.request_id is None
