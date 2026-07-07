"""Classifier routing + the fail-safe (guide §5)."""
import agents.classifier as clf


def test_routes_research_question():
    assert clf.classify("How does bind-testing work? Research this.") == "research"


def test_routes_draft():
    assert clf.classify("Write up a short post about model routing.") == "draft"


def test_routes_noise_for_fragment():
    assert clf.classify("ok") == "noise"


def test_routes_someday_for_plain_idea():
    assert clf.classify("A newsletter for my saved reading list, no rush.") == "someday"


def test_fail_safe_on_garbage_label(monkeypatch):
    # If the model returns something outside the four labels, we must NOT crash
    # and must NOT guess — we default to 'someday' to keep the note alive.
    monkeypatch.setattr(clf, "model_call", lambda **kw: "banana-not-a-label")
    assert clf.classify("anything at all") == "someday"


def test_valid_label_passes_through(monkeypatch):
    monkeypatch.setattr(clf, "model_call", lambda **kw: "  DRAFT \n")
    assert clf.classify("x") == "draft"
