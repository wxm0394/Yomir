# -*- coding: utf-8 -*-
"""
test_n202_p0.py — N202 P0-B: /api/ocr 透传行框与图片尺寸（.get 带默认锁）。

1. 引擎新形状（含 lines/line_boxes/image_width/image_height）→ 四字段逐值透传。
2. 引擎旧形状（不含这四键；N162/N165/N166/N168 桩同口径）→ 响应 lines=[]、
   line_boxes=[]、image_width=0、image_height=0 且 status=ok——锁 .get 默认值，
   防回归成直接下标（既有测试的桩没有这些键，直接下标会全挂）。
"""
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend import auth  # noqa: E402
import backend.main as m  # noqa: E402

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class _FullEngine:
    """新形状桩：N202 起真实引擎 recognize_bytes 的返回（四键齐全）。"""

    def recognize_bytes(self, data, order=None, progress_cb=None):
        return {
            "text": "白文",
            "lines": ["白文"],
            "line_boxes": [{"x": 10, "y": 20, "w": 300, "h": 40, "index": 0}],
            "line_count": 1,
            "image_width": 800,
            "image_height": 600,
            "junk_filtered": 0,
            "order": "cluster",
            "elapsed_sec": 0.0,
        }


class _OldShapeEngine:
    """旧形状桩：不含 lines/line_boxes/image_width/image_height 四键。"""

    def recognize_bytes(self, data, order=None, progress_cb=None):
        return {"text": "白文", "line_count": 1,
                "junk_filtered": 0, "order": "cluster", "elapsed_sec": 0.0}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(auth, "RATE_LIMITER", auth.RateLimiter())
    with TestClient(m.app) as c:
        yield c


def _post_ocr(client, monkeypatch, engine):
    monkeypatch.setattr(m, "get_engine", lambda: engine)
    monkeypatch.setattr(m, "is_available", lambda: True)
    return client.post("/api/ocr",
                       files={"file": ("p.png", PNG_MAGIC + b"\x00" * 56, "image/png")})


def test_ocr_passthrough_lines_boxes_and_image_size(client, monkeypatch):
    r = _post_ocr(client, monkeypatch, _FullEngine())
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["status"] == "ok"
    assert data["lines"] == ["白文"]
    assert data["line_boxes"] == [{"x": 10, "y": 20, "w": 300, "h": 40, "index": 0}]
    assert data["image_width"] == 800
    assert data["image_height"] == 600


def test_ocr_old_shape_engine_gets_safe_defaults(client, monkeypatch):
    r = _post_ocr(client, monkeypatch, _OldShapeEngine())
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["status"] == "ok"
    assert data["lines"] == []
    assert data["line_boxes"] == []
    assert data["image_width"] == 0
    assert data["image_height"] == 0
