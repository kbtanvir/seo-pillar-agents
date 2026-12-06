import pytest

from seo_pillar_agents.providers import ProviderError, make_provider
from seo_pillar_agents.providers import anthropic, ollama, openai


def test_anthropic_parses_text_and_usage(monkeypatch):
    seen = {}

    def fake(url, headers, payload, **kw):
        seen.update(headers=headers, payload=payload)
        return {"content": [{"type": "text", "text": "hi"}], "usage": {"input_tokens": 7, "output_tokens": 3}}

    monkeypatch.setattr(anthropic, "post_json", fake)
    c = make_provider("anthropic", None, "k").complete(system="s", prompt="p", agent="write", post="x")
    assert (c.text, c.tokens_in, c.tokens_out) == ("hi", 7, 3)
    assert seen["payload"]["system"] == "s"


def test_openai_parses_text_and_usage(monkeypatch):
    monkeypatch.setattr(
        openai,
        "post_json",
        lambda *a, **k: {"choices": [{"message": {"content": "yo"}}], "usage": {"prompt_tokens": 4, "completion_tokens": 2}},
    )
    c = make_provider("openai", "gpt-4o", "k").complete(system="s", prompt="p", agent="write", post="x")
    assert (c.text, c.tokens_in, c.tokens_out) == ("yo", 4, 2)


def test_ollama_needs_no_key(monkeypatch):
    monkeypatch.setattr(
        ollama, "post_json", lambda *a, **k: {"message": {"content": "ok"}, "prompt_eval_count": 5, "eval_count": 6}
    )
    c = make_provider("ollama", None, None).complete(system="s", prompt="p", agent="write", post="x")
    assert (c.text, c.tokens_in, c.tokens_out) == ("ok", 5, 6)


def test_paid_providers_require_a_key():
    for name in ("anthropic", "openai"):
        with pytest.raises(ProviderError):
            make_provider(name, None, None)


def test_deepseek_uses_openai_compatible_api(monkeypatch):
    seen = {}

    def fake(url, headers, payload, **kw):
        seen.update(url=url, model=payload["model"])
        return {"choices": [{"message": {"content": "ds"}}], "usage": {"prompt_tokens": 1, "completion_tokens": 2}}

    monkeypatch.setattr(openai, "post_json", fake)
    c = make_provider("deepseek", None, "k").complete(system="s", prompt="p", agent="write", post="x")
    assert c.text == "ds" and "deepseek" in seen["url"] and seen["model"] == "deepseek-chat"
