"""Consolidated report for one machine, with the history of runs."""

from __future__ import annotations

from pathlib import Path

from jevbench.report.render import VERDICT_ICON, _fmt, _table
from jevbench.report.summary import build_summary

VERDICT_TEXT = {"pass": "viável", "fail": "não viável", "unknown": "inconclusivo"}


def _latest(runs: list[Path]) -> Path:
    return sorted(runs)[-1]


def build_machine_report(machine_dir: str | Path) -> str:
    root = Path(machine_dir)
    runs = sorted(path for path in root.iterdir() if path.is_dir())
    if not runs:
        raise FileNotFoundError(f"no runs under {root}")
    latest = _latest(runs)
    summary = build_summary(latest)
    metrics = summary["metrics"]
    viability = summary["viability"]
    overall = viability.get("overall", "unknown")

    history = []
    for run in runs:
        try:
            run_summary = build_summary(run)
        except Exception:
            continue
        run_metrics = run_summary["metrics"]
        history.append(
            [
                run.name,
                _fmt(run_metrics.get("lat.best_p50_ms"), 2),
                _fmt(run_metrics.get("lat.worst_p95_ms"), 2),
                _fmt(run_metrics.get("mem.peak_mb"), 0),
                VERDICT_ICON.get(run_summary["viability"].get("overall"), "⚠️"),
            ]
        )

    header = (
        f"# {summary['machine_id']} — relatório consolidado"
        + chr(10) * 2
        + f"Última execução: `{latest.name}`. "
        + f"Veredito: {VERDICT_ICON.get(overall, '⚠️')} {VERDICT_TEXT.get(overall, 'inconclusivo')}."
    )
    headline = _table(
        ["Métrica", "Valor"],
        [
            ["menor p50 (ms)", _fmt(metrics.get("lat.best_p50_ms"), 2)],
            ["maior p95 (ms)", _fmt(metrics.get("lat.worst_p95_ms"), 2)],
            ["vazão máxima (req/s)", _fmt(metrics.get("lat.rps_max"), 2)],
            ["pico de RSS (MB)", _fmt(metrics.get("mem.peak_mb"), 0)],
            ["pico (% da RAM)", _fmt(metrics.get("mem.peak_pct_ram"), 2)],
            ["perda de acurácia (p.p.)", _fmt(metrics.get("acc.worst_loss_pp"), 1)],
        ],
    )
    history_table = _table(
        ["Execução", "p50 (ms)", "p95 (ms)", "pico (MB)", "Veredito"],
        history,
    )
    links = "\n".join(f"- [{run.name}]({run.name}/report.md)" for run in runs)
    return (
        header
        + chr(10) * 2
        + "## Números da última execução"
        + chr(10) * 2
        + headline
        + chr(10) * 2
        + "## Histórico"
        + chr(10) * 2
        + history_table
        + chr(10) * 2
        + "## Relatórios"
        + chr(10) * 2
        + links
        + chr(10)
    )


def write_machine_report(
    machine_id: str,
    results_root: str | Path = "results",
    out_dir: str | Path = "reports/machines",
) -> Path:
    target = Path(out_dir) / f"{machine_id}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build_machine_report(Path(results_root) / machine_id), encoding="utf-8")
    return target
