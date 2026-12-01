import os

import pytest

from agentscope import atomic


def test_a_transient_sharing_violation_is_retried_and_the_write_still_lands(tmp_path, monkeypatch):
    source, target = tmp_path / "a.tmp", tmp_path / "a.json"
    source.write_text("new")
    target.write_text("old")
    real, calls = os.replace, []

    def flaky(src, dst):
        calls.append(1)
        if len(calls) < 4:
            raise PermissionError(5, "Access is denied")
        return real(src, dst)

    monkeypatch.setattr(atomic.os, "replace", flaky)
    atomic.replace(source, target, sleep=lambda _: None)
    assert target.read_text() == "new" and not source.exists() and len(calls) == 4


def test_a_persistent_denial_is_raised_unchanged_after_the_last_attempt(tmp_path, monkeypatch):
    calls = []

    def denied(src, dst):
        calls.append(1)
        raise PermissionError(5, "Access is denied")

    monkeypatch.setattr(atomic.os, "replace", denied)
    with pytest.raises(PermissionError, match="Access is denied"):
        atomic.replace(tmp_path / "x", tmp_path / "y", attempts=5, sleep=lambda _: None)
    assert len(calls) == 5


def test_other_errors_are_not_retried(tmp_path):
    with pytest.raises(FileNotFoundError):
        atomic.replace(tmp_path / "missing", tmp_path / "y", sleep=lambda _: pytest.fail("must not retry"))
