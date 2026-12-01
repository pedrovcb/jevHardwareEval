"""Run E1 to E4 for one machine and write a validated result folder."""

from __future__ import annotations

import json
import platform
import sys
import time
import traceback
from datetime import UTC, datetime
from pathlib import Path

from jevbench import __version__
from jevbench.experiments import new_run_id, utc_now
from jevbench.experiments.e1_compat import run_e1
from jevbench.experiments.e2_latency import run_e2
from jevbench.experiments.e3_memory import run_e3
from jevbench.experiments.e4_accuracy import run_e4
from jevbench.io import load_and_validate, write_result_json
from jevbench.sysinfo import collect_machine

EXPERIMENTS = {
    "e1_compat": run_e1,
    "e2_latency": run_e2,
    "e3_memory": run_e3,
    "e4_accuracy": run_e4,
}


def available_variants(model_dir: str | Path | None) -> list[str]:
    """Variants whose model folder is actually present.

    The OpenVINO release extracts its files at the root of the model folder;
    GGUF variants, when installed, live in per-variant subfolders.
    """
    from jevbench.experiments.e4_accuracy import VARIANTS

    if model_dir is None:
        return list(VARIANTS)
    base = Path(model_dir)
    found = [
        name for name, config in VARIANTS.items() if (base / config["model_subdir"]).is_dir()
    ]
    if not found and (base / "model.json").exists():
        found = ["openvino_int8"]
    return found or list(VARIANTS)


def run_all(
    machine_id: str,
    binary: str,
    data_dir: str | Path,
    results_dir: str | Path = "results",
    model_dir: str | None = None,
    variants: list[str] | None = None,
    seed: int = 42,
    run_id: str | None = None,
    reference: str | None = None,
) -> Path:
    run_id = run_id or new_run_id()
    out = Path(results_dir) / machine_id / run_id
    out.mkdir(parents=True, exist_ok=False)
    schemas = Path(__file__).resolve().parents[2] / "schemas"
    started = utc_now()
    machine = collect_machine(machine_id)
    write_result_json(out / "machine.json", machine)
    load_and_validate(out / "machine.json", schemas / "machine.schema.json")

    variants = variants or available_variants(model_dir)
    log_lines = [
        f"[{started}] run_id={run_id} machine={machine_id}",
        f"[{started}] variants={variants} reference={reference or '(default)'}",
    ]
    results: dict[str, dict] = {}
    for name, runner in EXPERIMENTS.items():
        begin = time.perf_counter()
        log_lines.append(f"[{utc_now()}] start {name}")
        try:
            if name == "e2_latency":
                result = runner(
                    machine_id,
                    binary,
                    data_dir,
                    logical_cores=machine["cpu"]["logical_cores"],
                    model_dir=model_dir,
                    seed=seed,
                    run_id=run_id,
                )
            elif name == "e3_memory":
                result = runner(
                    machine_id, binary, data_dir, model_dir=model_dir, seed=seed, run_id=run_id
                )
            elif name == "e4_accuracy":
                result = runner(
                    machine_id,
                    binary,
                    data_dir,
                    model_dir=model_dir,
                    variants=variants,
                    reference=reference or "gguf_q8_0",
                    seed=seed,
                    run_id=run_id,
                )
            else:
                result = runner(
                    machine_id, binary, model_dir=model_dir, seed=seed, run_id=run_id
                )
            write_result_json(out / f"{name}.json", result)
            load_and_validate(out / f"{name}.json", schemas / "result.schema.json")
            results[name] = result
            log_lines.append(f"[{utc_now()}] done {name} in {time.perf_counter() - begin:.3f}s")
            if name == "e1_compat" and result["data"].get("status") != "ok":
                log_lines.append(f"[{utc_now()}] stopping after E1 failure")
                break
        except Exception:
            log_lines.append(f"[{utc_now()}] FAILED {name}\n{traceback.format_exc()}")
            break

    log_lines.append(f"[{utc_now()}] python={sys.version.split()[0]} jevbench={__version__}")
    log_lines.append(f"[{utc_now()}] platform={platform.platform()}")
    (out / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="jevbench run-all")
    parser.add_argument("--machine", required=True)
    parser.add_argument("--binary", default="jev")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--model-dir", default=None)
    parser.add_argument("--variants", nargs="+", default=None)
    parser.add_argument("--reference", default=None)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    out = run_all(
        args.machine,
        args.binary,
        args.data_dir,
        results_dir=args.results_dir,
        model_dir=args.model_dir,
        variants=args.variants,
        reference=args.reference,
        seed=args.seed,
    )
    print(json.dumps({"output": str(out), "finished_utc": datetime.now(UTC).isoformat()}, indent=2))
    return 0
