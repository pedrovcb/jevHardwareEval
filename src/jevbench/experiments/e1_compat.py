"""E1: does the Jev run at all on this machine?"""

from __future__ import annotations

import time

import psutil

from jevbench.experiments import make_envelope, new_run_id, utc_now
from jevbench.process import HealthCheckError


def check_prerequisites(min_free_ram_gb: float = 1.0) -> dict:
    from jevbench.sysinfo import has_avx2, is_apple_silicon

    free_gb = psutil.virtual_memory().available / 1024**3
    avx2 = has_avx2()
    apple = is_apple_silicon()
    ok = (avx2 or apple) and free_gb >= min_free_ram_gb
    return {
        "avx2": avx2,
        "apple_silicon": apple,
        "free_ram_gb": round(free_gb, 2),
        "min_free_ram_gb": min_free_ram_gb,
        "ok": ok,
    }


def run_e1(
    machine_id: str,
    binary: str,
    model_dir: str | None = None,
    port: int = 8017,
    threads: int | None = None,
    timeout: float = 120.0,
    seed: int = 42,
    run_id: str | None = None,
    start_fn=None,
    client_cls=None,
    stop_fn=None,
) -> dict:
    from jevbench.client import JevClient
    from jevbench.process import rss_mb, start_server, stop_server

    start_fn = start_fn or start_server
    client_cls = client_cls or JevClient
    stop_fn = stop_fn or stop_server
    run_id = run_id or new_run_id()
    started_utc = utc_now()
    started = time.perf_counter()
    prereq = check_prerequisites()
    data = {
        "status": "ok",
        "failure_stage": None,
        "error": None,
        "startup_s": None,
        "rss_idle_mb": None,
        "prerequisites": prereq,
        "health": None,
    }
    config = {"threads": threads, "timeout_s": timeout, "min_free_ram_gb": 1.0}

    if not prereq["ok"]:
        data.update(status="fail", failure_stage="startup", error="prerequisites not met")
        return make_envelope(
            "e1_compat", machine_id, run_id, seed, config, _jev(None), started_utc, data
        )

    proc = None
    try:
        proc, health = start_fn(binary, model_dir, threads, port, timeout)
        data["startup_s"] = round(time.perf_counter() - started, 3)
        data["health"] = health
        data["rss_idle_mb"] = round(rss_mb(proc.pid), 1)
        client = client_cls(base_url=f"http://127.0.0.1:{port}")
        try:
            client.decide("The policy allows refunds within 30 days.", ["Does it allow refunds?"])
        finally:
            client.close()
    except HealthCheckError as exc:
        data.update(status="fail", failure_stage="health", error=str(exc))
    except Exception as exc:  # noqa: BLE001 - the failure is a result
        stage = "startup" if data["startup_s"] is None else "request"
        data.update(status="fail", failure_stage=stage, error=str(exc))
    finally:
        if proc is not None:
            stop_fn(proc)

    jev = _jev(data["health"])
    return make_envelope("e1_compat", machine_id, run_id, seed, config, jev, started_utc, data)


def _jev(health: dict | None) -> dict:
    health = health or {}
    return {
        "binary_version": None,
        "model_sha256": health.get("fingerprint") or health.get("model_sha256"),
        "variant": "openvino_int8",
    }
