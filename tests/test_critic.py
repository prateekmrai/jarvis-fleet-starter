"""Critic defaults to block when unsure (guide §7)."""
import agents.critic as cr


def test_pass_is_respected(monkeypatch):
    monkeypatch.setattr(cr, "model_call", lambda **kw: "pass")
    assert cr.review("plan", "draft")["verdict"] == "pass"


def test_explicit_block(monkeypatch):
    monkeypatch.setattr(cr, "model_call", lambda **kw: "block — invented a count")
    assert cr.review("plan", "draft")["verdict"] == "block"


def test_defaults_to_block_on_ambiguous_response(monkeypatch):
    # A garbled / non-committal critic response must fail closed, not wave through.
    monkeypatch.setattr(cr, "model_call", lambda **kw: "well, maybe, hard to say")
    assert cr.review("plan", "draft")["verdict"] == "block"


def test_empty_response_blocks(monkeypatch):
    monkeypatch.setattr(cr, "model_call", lambda **kw: "")
    assert cr.review("plan", "draft")["verdict"] == "block"
