"""E2: latency and throughput across threads, text size and question count."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Scenario:
    threads: int
    text_size: str
    n_questions: int
    cache_mode: str = "distinct"

    @property
    def key(self) -> str:
        return f"t{self.threads}_{self.text_size}_q{self.n_questions}_{self.cache_mode}"


def build_scenarios(
    logical_cores: int,
    text_sizes: tuple[str, ...] = ("short", "long"),
    question_counts: tuple[int, ...] = (1, 3),
) -> list[Scenario]:
    """Build the factorial matrix, never exceeding the logical core count."""
    threads: list[int] = []
    for requested in (2, 4, 8, "all"):
        value = logical_cores if requested == "all" else min(int(requested), logical_cores)
        if value not in threads:
            threads.append(value)

    scenarios: list[Scenario] = []
    for thread_count in threads:
        for text_size in text_sizes:
            for n_questions in question_counts:
                scenarios.append(Scenario(thread_count, text_size, n_questions, "distinct"))
            scenarios.append(Scenario(thread_count, text_size, 1, "repeat"))
    return scenarios


WARMUP = 3
REPEATS = 30
COOLDOWN_S = 20.0
THROUGHPUT_S = 60.0


def make_questions(n: int) -> list[dict[str, str]]:
    return [
        {
            "type": "noul",
            "instructions": f"Is statement {index + 1} supported by the text?",
        }
        for index in range(n)
    ]


def warmup(client, texts: list[str], n_questions: int, warmup_n: int = WARMUP) -> None:
    questions = make_questions(n_questions)
    for index in range(warmup_n):
        client.decide(texts[index % len(texts)], questions)


def choose_text(texts: list[str], index: int, cache_mode: str) -> str:
    if cache_mode == "repeat":
        return texts[0]
    if cache_mode == "distinct":
        return texts[index % len(texts)]
    raise ValueError(f"unknown cache mode: {cache_mode}")


def load_texts(data_dir, text_size: str) -> list[str]:
    paths = sorted(Path(data_dir, "texts").glob(f"{text_size}_*.txt"))
    if not paths:
        raise FileNotFoundError(f"no {text_size} texts under {data_dir}")
    return [path.read_text(encoding="utf-8") for path in paths]


def shuffle_scenarios(scenarios: list[Scenario], seed: int) -> list[Scenario]:
    import random

    shuffled = list(scenarios)
    random.Random(seed).shuffle(shuffled)
    return shuffled


def cooldown(seconds: float = COOLDOWN_S, sleep_fn=None) -> None:
    import time

    sleep_fn = sleep_fn or time.sleep
    if seconds > 0:
        sleep_fn(seconds)


def throughput(
    client, texts: list[str], n_questions: int, duration_s: float = THROUGHPUT_S
) -> float:
    """Sequential requests completed per second during ``duration_s``."""
    import time

    questions = make_questions(n_questions)
    deadline = time.perf_counter() + duration_s
    completed = 0
    index = 0
    while time.perf_counter() < deadline:
        client.decide(texts[index % len(texts)], questions)
        completed += 1
        index += 1
    return completed / duration_s


def summarize_scenario(
    scenario: Scenario, samples_ms: list[float], throughput_rps: float | None = None
) -> dict:
    from jevbench.stats import bootstrap_ci, summarize

    summary = summarize(samples_ms)
    return {
        "key": scenario.key,
        "threads": scenario.threads,
        "text_size": scenario.text_size,
        "n_questions": scenario.n_questions,
        "cache_mode": scenario.cache_mode,
        "samples_ms": [round(value, 3) for value in samples_ms],
        "summary": summary,
        "median_ci95_ms": [round(value, 3) for value in bootstrap_ci(samples_ms)],
        "throughput_rps": throughput_rps,
    }


def run_e2(
    machine_id: str,
    binary: str,
    data_dir,
    logical_cores: int,
    model_dir: str | None = None,
    port: int = 8017,
    seed: int = 42,
    warmup_n: int = WARMUP,
    repeats: int = REPEATS,
    cooldown_s: float = COOLDOWN_S,
    throughput_s: float = THROUGHPUT_S,
    timeout: float = 30.0,
    run_id: str | None = None,
    start_fn=None,
    stop_fn=None,
    client_cls=None,
    sleep_fn=None,
) -> dict:
    from jevbench.client import JevClient
    from jevbench.experiments import make_envelope, new_run_id, utc_now
    from jevbench.process import start_server, stop_server

    start_fn = start_fn or start_server
    stop_fn = stop_fn or stop_server
    client_cls = client_cls or JevClient
    run_id = run_id or new_run_id()
    started_utc = utc_now()
    texts = {size: load_texts(data_dir, size) for size in ("short", "long")}
    scenarios = shuffle_scenarios(build_scenarios(logical_cores), seed)
    results = []

    for scenario in scenarios:
        proc = None
        try:
            proc, _health = start_fn(binary, model_dir, scenario.threads, port, timeout)
            client = client_cls(base_url=f"http://127.0.0.1:{port}", timeout=timeout)
            try:
                scenario_texts = texts[scenario.text_size]
                warmup(client, scenario_texts, scenario.n_questions, warmup_n)
                samples = []
                for index in range(repeats):
                    text = choose_text(scenario_texts, index, scenario.cache_mode)
                    elapsed_ms, _payload = client.decide(
                        text, make_questions(scenario.n_questions)
                    )
                    samples.append(elapsed_ms)
                rps = throughput(
                    client, scenario_texts, scenario.n_questions, duration_s=throughput_s
                )
                results.append(summarize_scenario(scenario, samples, rps))
            finally:
                client.close()
        except Exception as exc:  # noqa: BLE001 - a failed scenario is data
            results.append({"key": scenario.key, "threads": scenario.threads, "error": str(exc)})
        finally:
            if proc is not None:
                stop_fn(proc)
            cooldown(cooldown_s, sleep_fn=sleep_fn)

    data = {
        "scenarios": results,
        "texts": {
            size: [
                path.name
                for path in sorted((Path(data_dir) / "texts").glob(f"{size}_*.txt"))
            ]
            for size in ("short", "long")
        },
    }
    config = {
        "warmup": warmup_n,
        "repeats": repeats,
        "cooldown_s": cooldown_s,
        "throughput_s": throughput_s,
        "seed": seed,
    }
    jev = {"binary_version": None, "model_sha256": None, "variant": "openvino_int8"}
    return make_envelope("e2_latency", machine_id, run_id, seed, config, jev, started_utc, data)
