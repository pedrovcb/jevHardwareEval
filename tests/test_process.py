import os
import subprocess
import sys
import time

from jevbench.process import RssSampler, server_command, stop_server


def test_server_command_uses_the_serve_subcommand():
    assert server_command("jev") == ["jev", "serve", "--port", "8017"]
    assert server_command("bin/jev", "model", 4, 9000) == [
        "bin/jev",
        "serve",
        "--model-dir",
        "model",
        "--threads",
        "4",
        "--port",
        "9000",
    ]


def test_rss_sampler_returns_positive_peak():
    with RssSampler(os.getpid(), interval_s=0.01) as sampler:
        time.sleep(0.05)
    assert sampler.peak_mb > 0


def test_stop_server_terminates_process():
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    stop_server(proc, timeout=5)
    assert proc.poll() is not None
