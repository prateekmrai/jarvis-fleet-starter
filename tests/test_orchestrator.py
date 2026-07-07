"""Orchestrator judges success by the artifact, not the exit code (guide §8).

NOTE: these tests never pass save_approved=True, so the irreversible save step
stays INERT — side-effecting verbs don't fire in tests.
"""
import orchestrator as orch


def test_looks_complete_accepts_a_real_digest():
    good = "# Weekly Digest\n\nHere are the themes worth your time this week, plenty of words here."
    assert orch.looks_complete(good) is True


def test_looks_complete_rejects_empty():
    assert orch.looks_complete("") is False
    assert orch.looks_complete("   ") is False


def test_looks_complete_rejects_missing_header():
    assert orch.looks_complete("just some text with no digest header at all here") is False


def test_looks_complete_rejects_too_short():
    assert orch.looks_complete("# Weekly Digest\n\ntiny") is False


def test_save_is_inert_without_approval():
    # The guardrail must block the irreversible save when not explicitly approved.
    from guardrails import ActionBlocked
    import pytest

    with pytest.raises(ActionBlocked):
        orch.save_digest("# Weekly Digest\n\nbody", approved=False)
