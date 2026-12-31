# -*- coding: utf-8 -*-
"""test_n207_backend.py — N207 后端质量轮回归测试。

- 中世文書 44 字零假名样本（御教書・沙汰・下知・上洛・承及・候 1 字）：
  detect_soro_bun 不再误拦（密度分支 soro>=2 门）、detect_hentai_kanbun=True
  （中世文書語彙标记合计 7.0≥閾値 4.5）；
- night190a 战国候文夹具一例（候 6 字）detect_soro_bun 仍 True；
- llm.py modern prompt（kanbun 模板）含受身「為X所Y」与二重否定「未嘗不」警告串；
- 词库 N207 三条（急度・錐・無拠）可查（LEXICON_EXTRA2 词形＋find_in_lexicon2
  等价入口）、extra2=2064・全库=2562・词头全唯一；
- backend 全 .py・README.md・frontend/src（.ts/.tsx）无侯文（docs/ 历史存档不计）。
"""
import pathlib

from backend.main import detect_hentai_kanbun, detect_soro_bun, hentai_kanbun_score

ROOT = pathlib.Path(__file__).resolve().parents[1]

# 任务书样本1：44 字、零假名、候×1（中世文書・御教書類）
SAMPLE_CHUSEI = "依去月廿五日御教書之旨以使者令催促之處依無其沙汰不能上洛之由承及候訖仍急度可被加下知者也"
# tests/test_night190a_soro.py 夹具一例（战国候文・候 6 字）
SORO_N190A = "御機嫌能被成御座候哉恐悦至極奉存候先日被仰出候趣承知仕候御意之通可仕候間御安心可被下候"


def test_n207_sample1_diverted_to_hentai_not_soro():
    assert len(SAMPLE_CHUSEI) == 44
    assert SAMPLE_CHUSEI.count("候") == 1
    assert detect_soro_bun(SAMPLE_CHUSEI) is False
    assert detect_hentai_kanbun(SAMPLE_CHUSEI) is True
    assert hentai_kanbun_score(SAMPLE_CHUSEI) >= 4.5


def test_night190a_positive_sample_still_soro():
    assert SORO_N190A.count("候") == 6
    assert detect_soro_bun(SORO_N190A) is True


def test_llm_modern_prompt_warnings():
    src = (ROOT / "backend" / "llm.py").read_text(encoding="utf-8")
    assert "為X所Y" in src
    assert "未嘗不" in src
    assert "未嘗不嘆息" in src


def test_lexicon_n207_three_words_and_total():
    from backend.glossary_lexicon_extra2 import (
        LEXICON_EXTRA2, N207_CHUSEI_BUNSHO, _ORDERED_ALL, find_in_lexicon2)
    assert len(N207_CHUSEI_BUNSHO) == 3
    assert len(LEXICON_EXTRA2) == 2064
    assert len(_ORDERED_ALL) == 2562
    assert len({e["word"] for e in _ORDERED_ALL}) == 2562   # 词头全唯一
    words = {e["word"] for e in LEXICON_EXTRA2}
    for w in ("急度", "錐", "無拠"):
        assert w in words, w
        hits = find_in_lexicon2(w)
        assert any(h["word"] == w for h in hits), w


def test_no_koubun_typo_left():
    """backend 全 .py・README.md・frontend/src 无侯文（docs/ 历史存档不计）。"""
    for p in sorted((ROOT / "backend").rglob("*.py")):
        assert "侯文" not in p.read_text(encoding="utf-8"), p.name
    assert "侯文" not in (ROOT / "README.md").read_text(encoding="utf-8")
    fe = ROOT / "frontend" / "src"
    for p in sorted(fe.rglob("*.ts")) + sorted(fe.rglob("*.tsx")):
        assert "侯文" not in p.read_text(encoding="utf-8"), p.name
