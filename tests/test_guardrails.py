"""Answer-vs-act guardrail: default to answer, block unflagged actions (guide §14)."""
import pytest

from guardrails import gate, require, ActionBlocked


def test_blocks_unflagged_action():
    # The resting state is 'answer'. A side effect with no approval is refused.
    d = gate("send", approved=False)
    assert d.allowed is False


def test_irreversible_needs_naming_the_action():
    # Broad context is not broad permission: an approval that doesn't NAME the
    # irreversible action is not enough.
    d = gate("delete", approved=True, imperative="please tidy things up")
    assert d.allowed is False


def test_explicit_approval_naming_the_action_allows_it():
    d = gate("delete", approved=True, imperative="delete the temp files now")
    assert d.allowed is True


def test_require_raises_when_blocked():
    with pytest.raises(ActionBlocked):
        require("publish", approved=False)


def test_require_passes_when_explicitly_approved():
    # Should not raise.
    require("publish", approved=True, imperative="publish the digest")


def test_non_irreversible_action_allowed_with_bare_approval():
    # A side effect that isn't in the irreversible set only needs the approval flag.
    assert gate("tag", approved=True).allowed is True
