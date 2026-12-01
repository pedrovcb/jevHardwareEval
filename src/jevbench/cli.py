"""Command-line entry point for jevbench."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from jevbench.sysinfo import collect_machine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jevbench", description="Benchmark do Jev em CPU")
    sub = parser.add_subparsers(dest="command", required=True)

    sysinfo = sub.add_parser("sysinfo", help="coleta metadados da máquina")
    sysinfo.add_argument("--machine", required=True, help="identificador da máquina, ex. C1")
    sysinfo.add_argument(
        "--out", type=Path, default=None, help="grava machine.json no caminho dado"
    )
    sysinfo.add_argument("--notes", default="", help="observações livres")

    validate = sub.add_parser("validate", help="valida os JSON de results/")
    validate.add_argument("--root", type=Path, default=Path("results"))

    report = sub.add_parser("report", help="gera o relatório Markdown de uma execução")
    report.add_argument("--machine", required=True)
    report.add_argument("--run", default="latest")
    report.add_argument("--run-dir", type=Path, default=None)
    report.add_argument("--check", action="store_true", help="falha se o relatório estiver velho")
    report.add_argument("--consolidate", action="store_true", help="gera o relatório da máquina")
    report.add_argument("--results-dir", type=Path, default=Path("results"))
    report.add_argument("--compare", action="store_true", help="gera a comparação entre máquinas")

    for name in ("e1", "e2", "e3", "e4", "run-all"):
        experiment = sub.add_parser(name)
        experiment.add_argument("--machine", required=True)
        experiment.add_argument("--binary", default="jev")
        experiment.add_argument("--data-dir", type=Path, default=Path("data"))
        experiment.add_argument("--results-dir", type=Path, default=Path("results"))
        experiment.add_argument("--model-dir", default=None)
        experiment.add_argument("--port", type=int, default=8017)
        experiment.add_argument("--seed", type=int, default=42)
        experiment.add_argument("--variants", nargs="+", default=None)
        experiment.add_argument("--reference", default=None)
    return parser


def cmd_sysinfo(args: argparse.Namespace) -> int:
    machine = collect_machine(args.machine, notes=args.notes)
    text = json.dumps(machine, ensure_ascii=False, indent=2, sort_keys=True)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "sysinfo":
        return cmd_sysinfo(args)
    if args.command == "run-all":
        from jevbench.run_all import run_all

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
        print(out)
        return 0
    if args.command in {"e1", "e2", "e3", "e4"}:
        return cmd_experiment(args)
    if args.command == "report":
        return cmd_report(args)
    if args.command == "validate":
        checked, errors = validate_results(args.root)
        for error in errors:
            print(error)
        print(f"{checked} arquivo(s) válido(s), {len(errors)} erro(s)")
        return 1 if errors else 0
    return 2


def validate_results(root: Path) -> tuple[int, list[str]]:
    """Validate every machine.json and e*.json below ``root``."""
    from jevbench.io import load_and_validate

    schemas = Path(__file__).resolve().parents[2] / "schemas"
    errors: list[str] = []
    checked = 0
    for path in sorted(root.rglob("*.json")):
        name = path.name
        if name == "machine.json":
            schema = schemas / "machine.schema.json"
        elif name.startswith("e") and name.endswith(".json"):
            schema = schemas / "result.schema.json"
        elif name == "summary.json":
            schema = schemas / "summary.schema.json"
        else:
            continue
        try:
            load_and_validate(path, schema)
            checked += 1
        except Exception as exc:  # noqa: BLE001 - report the concrete validation error
            errors.append(f"{path}: {exc}")
    return checked, errors


def resolve_run_dir(machine: str, run: str, run_dir: Path | None = None) -> Path:
    if run_dir is not None:
        return run_dir
    base = Path("results") / machine
    if run == "latest":
        candidates = sorted(path for path in base.iterdir() if path.is_dir())
        if not candidates:
            raise SystemExit(f"nenhuma execução em {base}")
        return candidates[-1]
    return base / run


def cmd_report(args: argparse.Namespace) -> int:
    from jevbench.report.render import render_report
    from jevbench.report.summary import write_summary

    run_dir = resolve_run_dir(args.machine, args.run, args.run_dir)
    text = render_report(run_dir)
    path = run_dir / "report.md"
    summary_path = run_dir / "summary.json"
    if args.check:
        return _check_report(run_dir, text, path, summary_path)
    path.write_text(text, encoding="utf-8")
    print(path)
    print(write_summary(run_dir))
    if args.consolidate:
        from jevbench.report.machine import write_machine_report

        print(write_machine_report(args.machine, args.results_dir))
    if args.compare:
        from jevbench.report.compare import write_comparison

        print(write_comparison(args.results_dir))
    return 0


def _check_report(run_dir: Path, text: str, path: Path, summary_path: Path) -> int:
    from jevbench.io import load_json
    from jevbench.report.summary import build_summary

    errors = []
    if not path.exists():
        errors.append(f"falta {path}")
    elif path.read_text(encoding="utf-8") != text:
        errors.append(f"{path} desatualizado")
    if not summary_path.exists():
        errors.append(f"falta {summary_path}")
    else:
        existing = load_json(summary_path)
        current = build_summary(run_dir)
        for key in ("metrics", "viability"):
            if existing.get(key) != current.get(key):
                errors.append(f"{summary_path}: {key} divergente")
    for error in errors:
        print(error)
    if not errors:
        print("relatório atualizado")
    return 1 if errors else 0


def cmd_experiment(args: argparse.Namespace) -> int:
    from jevbench.experiments import new_run_id
    from jevbench.experiments.e1_compat import run_e1
    from jevbench.experiments.e2_latency import run_e2
    from jevbench.experiments.e3_memory import run_e3
    from jevbench.experiments.e4_accuracy import run_e4
    from jevbench.io import write_result_json

    run_id = new_run_id()
    out_dir = args.results_dir / args.machine / run_id
    out_dir.mkdir(parents=True, exist_ok=False)
    machine = collect_machine(args.machine)
    write_result_json(out_dir / "machine.json", machine)

    if args.command == "e1":
        result = run_e1(
            args.machine,
            args.binary,
            model_dir=args.model_dir,
            port=args.port,
            seed=args.seed,
            run_id=run_id,
        )
        name = "e1_compat"
    elif args.command == "e2":
        result = run_e2(
            args.machine,
            args.binary,
            args.data_dir,
            logical_cores=machine["cpu"]["logical_cores"],
            model_dir=args.model_dir,
            port=args.port,
            seed=args.seed,
            run_id=run_id,
        )
        name = "e2_latency"
    elif args.command == "e3":
        result = run_e3(
            args.machine,
            args.binary,
            args.data_dir,
            model_dir=args.model_dir,
            port=args.port,
            seed=args.seed,
            run_id=run_id,
        )
        name = "e3_memory"
    else:
        result = run_e4(
            args.machine,
            args.binary,
            args.data_dir,
            model_dir=args.model_dir,
            variants=args.variants,
            reference=args.reference,
            port=args.port,
            seed=args.seed,
            run_id=run_id,
        )
        name = "e4_accuracy"
    write_result_json(out_dir / f"{name}.json", result)
    print(out_dir / f"{name}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
