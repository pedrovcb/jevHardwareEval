import os

import pytest

from jevbench.experiments import e1_compat
from jevbench.process import HealthCheckError


class FakeProc:
    pid = os.getpid()

    def poll(self):
        return None


class FakeClient:
    def __init__(self, **_kwargs):
        pass

    def close(self):
        pass

    def decide(self, *_args, **_kwargs):
        return 1.0, {"output_tokens": 0}


def test_prerequisites_reports_reason():
    result = e1_compat.check_prerequisites(min_free_ram_gb=0.0)
    assert set(result) >= {"avx2", "apple_silicon", "free_ram_gb", "ok"}


def test_e1_success(monkeypatch):
    monkeypatch.setattr(
        e1_compat,
        "check_prerequisites",
        lambda: {"avx2": True, "apple_silicon": False, "free_ram_gb": 8.0, "ok": True},
    )
    result = e1_compat.run_e1(
        "C1",
        "jev",
        start_fn=lambda *_a: (FakeProc(), {"status": "ready", "fingerprint": "abc"}),
        client_cls=FakeClient,
        stop_fn=lambda _p: None,
    )
    assert result["data"]["status"] == "ok"
    assert result["data"]["failure_stage"] is None
    assert result["data"]["startup_s"] >= 0
    assert result["jev"]["model_sha256"] == "abc"


def test_e1_health_failure(monkeypatch):
    monkeypatch.setattr(
        e1_compat,
        "check_prerequisites",
        lambda: {"avx2": True, "apple_silicon": False, "free_ram_gb": 8.0, "ok": True},
    )

    def fail(*_a):
        raise HealthCheckError("no health")

    result = e1_compat.run_e1("C1", "jev", start_fn=fail, stop_fn=lambda _p: None)
    assert result["data"]["status"] == "fail"
    assert result["data"]["failure_stage"] == "health"


def test_e1_startup_failure(monkeypatch):
    monkeypatch.setattr(
        e1_compat,
        "check_prerequisites",
        lambda: {"avx2": True, "apple_silicon": False, "free_ram_gb": 8.0, "ok": True},
    )

    def fail(*_a):
        raise OSError("binary not found")

    result = e1_compat.run_e1("C1", "jev", start_fn=fail, stop_fn=lambda _p: None)
    assert result["data"]["failure_stage"] == "startup"


def test_e1_stops_on_prerequisite_failure(monkeypatch):
    monkeypatch.setattr(
        e1_compat,
        "check_prerequisites",
        lambda: {"avx2": False, "apple_silicon": False, "free_ram_gb": 0.5, "ok": False},
    )
    result = e1_compat.run_e1("C1", "jev", start_fn=lambda *_a: pytest.fail("must not start"))
    assert result["data"]["status"] == "fail"
    assert result["data"]["failure_stage"] == "startup"
