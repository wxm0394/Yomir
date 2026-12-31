# -*- coding: utf-8 -*-
"""N208: 語釈の読み・意味を詞庫ヒットで強制上書き。

背景（2026-12-31 live 実測）：「…仍急度可被加下知者也」の語釈で、意味は
詞庫どおり（急度＝きっと・必ず。確実に。）なのに、読みだけ LLM が
「きゅうと」と改変して返した。根因：詞庫ヒット（lexicon_lines）は prompt
参考でしかなく、LLM が読みを採用する保証がない。修法：glossary() の二つの
return（_extract_json・best_salvage）を _apply_lexicon_override に通し、
語頭がヒット語頭と完全一致する項目だけ詞庫値で上書きする。

mock 方針：llm._chat を monkeypatch で差し替える（真 LLM は叩かない）。
test_night174 の fake_chat 夹具の _chat 直差し替え版。ヒット外の自創語頭
（偽詞）の検証語は「妄撰知者」——入力テキストの部分文字列でない語頭は
find_in_lexicon2 の命中集に絶対に入らない（命中は text.find で決まる）ため、
詞庫の内容に依存しない決定的判定になる。live 実測で問題になった「知者」は
詞庫在庫（ちしゃ）でありテキスト内にも出現するため、max_hits=5 の内訳次第で
命中し得る＝検証語としては非決定的なので使わない。
"""
import json

import pytest

from backend import llm

TEXT = "仍急度可被加下知者也"
LEX_WORD = "急度"
FAKE_WORD = "妄撰知者"


@pytest.fixture
def fake_chat(monkeypatch):
    """llm._chat を差し替える（glossary() 内の呼び出しを拾う）。"""
    calls = []

    def install(responses):
        queue = list(responses)

        def fake_chat(messages, timeout=60, model_override=None, max_tokens=None):
            calls.append((timeout, max_tokens))
            return queue.pop(0)

        monkeypatch.setattr(llm, "_chat", fake_chat)
        return calls

    monkeypatch.setenv("KANBUN_LLM_API_KEY", "test-key")
    monkeypatch.setenv("KANBUN_LLM_MODEL", "race")
    monkeypatch.delenv("KANBUN_LLM_HENTAI_MODEL", raising=False)
    monkeypatch.delenv("KANBUN_LLM_GLOSSARY_MAX_TOKENS", raising=False)
    return install


def test_precondition_hit_set():
    """不変条件の明示：急度 は命中集に入り、FAKE_WORD は入り得ない。"""
    hits = llm.find_in_lexicon2(TEXT, max_hits=5)
    words = [h["word"] for h in hits]
    assert LEX_WORD in words
    assert FAKE_WORD not in words
    assert FAKE_WORD not in TEXT


def test_llm_reading_overridden_by_lexicon(fake_chat):
    fake_chat(['[{"word":"急度","reading":"きゅうと","meaning":"急ぎ急ぎ"}]'])
    out = llm.glossary(TEXT, "")
    assert out[0]["word"] == "急度"
    assert out[0]["reading"] == "きっと"
    assert "必ず" in out[0]["meaning"]


def test_non_hit_word_kept_as_is(fake_chat):
    resp = json.dumps(
        [{"word": LEX_WORD, "reading": "きゅうと", "meaning": "急ぎ急ぎ"},
         {"word": FAKE_WORD, "reading": "もうせんちしゃ", "meaning": "偽詞エントリ"}],
        ensure_ascii=False)
    fake_chat([resp])
    out = llm.glossary(TEXT, "")
    over = [e for e in out if e["word"] == LEX_WORD]
    fake = [e for e in out if e["word"] == FAKE_WORD]
    assert len(out) == 2
    assert over and over[0]["reading"] == "きっと"
    assert "必ず" in over[0]["meaning"]
    assert fake and fake[0]["reading"] == "もうせんちしゃ"
    assert fake[0]["meaning"] == "偽詞エントリ"


def test_salvage_path_also_overridden(fake_chat):
    # 1 個目のオブジェクトは閉じているが配列の ] が無い → _extract_json は
    # ValueError（N173 経路）→ salvage が完全オブジェクトを拾う（N174 経路）。
    truncated = ('[{"word": "急度", "reading": "きゅうと", "meaning": "急ぎ急ぎ"},\n'
                 '  {"word": "妄撰知者", "reading": "もうせんちしゃ", "meaning": "偽')
    fake_chat([truncated, truncated])
    out = llm.glossary(TEXT, "")
    assert [e["word"] for e in out] == ["急度"]
    assert out[0]["reading"] == "きっと"
    assert "必ず" in out[0]["meaning"]


def test_apply_lexicon_override_pure_function():
    hits = [{"word": "急度", "reading": "きっと", "meaning": "必ず。確実に。"}]
    entries = [{"word": "急度", "reading": "きゅうと", "meaning": "急ぎ急ぎ", "extra": 1}]
    out = llm._apply_lexicon_override(entries, hits)
    assert out[0]["reading"] == "きっと"
    assert out[0]["meaning"] == "必ず。確実に。"
    assert out[0]["extra"] == 1
    # 空配列・ヒット外は透過
    assert llm._apply_lexicon_override([], []) == []
    assert llm._apply_lexicon_override([], hits) == []
    assert llm._apply_lexicon_override([{"word": LEX_WORD, "reading": "x", "meaning": "y"}], []) == [
        {"word": LEX_WORD, "reading": "x", "meaning": "y"}]
    assert llm._apply_lexicon_override([{"word": FAKE_WORD, "reading": "r", "meaning": "m"}], hits) == [
        {"word": FAKE_WORD, "reading": "r", "meaning": "m"}]
