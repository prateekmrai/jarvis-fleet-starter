"""Planner produces a plan, and kicks back thin notes (guide §6)."""
import agents.planner as pl


def test_produces_plan_for_real_note():
    out = pl.plan_note("Draft a weekly digest of the best saved threads this week.")
    assert out["ok"] is True
    assert "Goal:" in out["plan"]
    assert "Open questions:" in out["plan"]


def test_kicks_back_thin_note():
    # A note too thin to plan must be refused, not padded into confident nonsense.
    out = pl.plan_note("hmm")
    assert out["ok"] is False
    assert out["reason"] == "too_thin"


def test_kicks_back_on_sentinel(monkeypatch):
    monkeypatch.setattr(pl, "model_call", lambda **kw: pl.TOO_THIN)
    out = pl.plan_note("a note long enough to reach the model call here")
    assert out["ok"] is False
