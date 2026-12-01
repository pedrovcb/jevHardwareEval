"""Start, stop and sample the Jev server process."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import httpx


class HealthCheckError(RuntimeError):
    """Raised when the server does not answer /health in time."""


def wait_for_health(base_url: str, timeout: float = 120.0) -> dict:
    deadline = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            response = httpx.get(f"{base_url.rstrip('/')}/health", timeout=2.0)
            if response.status_code == 200:
                return response.json()
        except httpx.HTTPError as exc:
            last_error = exc
        time.sleep(0.25)
    raise HealthCheckError(f"server did not become healthy in {timeout}s: {last_error}")


def server_command(
    binary: str | Path,
    model_dir: str | Path | None = None,
    threads: int | None = None,
    port: int = 8017,
) -> list[str]:
    """Build the ``jev serve`` invocation used by the experiments."""
    command = [str(binary), "serve"]
    if model_dir is not None:
        command += ["--model-dir", str(model_dir)]
    if threads is not None:
        command += ["--threads", str(threads)]
    command += ["--port", str(port)]
    return command


def start_server(
    binary: str | Path,
    model_dir: str | Path | None = None,
    threads: int | None = None,
    port: int = 8017,
    timeout: float = 120.0,
) -> tuple[subprocess.Popen, dict]:
    command = server_command(binary, model_dir, threads, port)
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        health = wait_for_health(f"http://127.0.0.1:{port}", timeout=timeout)
    except Exception:
        stop_server(proc)
        raise
    return proc, health


def stop_server(proc: subprocess.Popen, timeout: float = 10.0) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=timeout)


def rss_mb(pid: int) -> float:
    import psutil

    process = psutil.Process(pid)
    total = process.memory_info().rss
    for child in process.children(recursive=True):
        try:
            total += child.memory_info().rss
        except psutil.NoSuchProcess:
            pass
    return total / (1024 * 1024)


class RssSampler:
    """Sample the RSS of a process tree in a background thread."""

    def __init__(self, pid: int, interval_s: float = 0.05) -> None:
        import threading

        self.pid = pid
        self.interval_s = interval_s
        self.samples: list[tuple[float, float]] = []
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        started = time.perf_counter()
        while not self._stop.is_set():
            try:
                self.samples.append(((time.perf_counter() - started) * 1000.0, rss_mb(self.pid)))
            except Exception:
                self._stop.set()
            time.sleep(self.interval_s)

    def __enter__(self) -> "RssSampler":
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._stop.set()
        self._thread.join(timeout=5.0)

    @property
    def peak_mb(self) -> float:
        return max((value for _ms, value in self.samples), default=0.0)
