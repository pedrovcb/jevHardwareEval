"""Render a run folder as a human-readable Markdown report."""

from __future__ import annotations

import hashlib
from pathlib import Path

from jevbench.report.notes import read_notes
from jevbench.report.summary import build_summary, load_run

VERDICT_ICON = {"pass": "✅", "fail": "❌", "unknown": "⚠️"}


def _fmt(value, digits: int = 1) -> str:
    if value is None:
        return "n/d"
    if isinstance(value, bool):
        return "sim" if value else "não"
    if isinstance(value, (int, str)):
        return str(value)
    return f"{value:.{digits}f}"


def _table(headers: list[str], rows: list[list[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("|" + "|".join(["---"] * len(headers)) + "|")
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def _header(summary: dict, machine: dict) -> str:
    metrics = summary["metrics"]
    viability = summary["viability"]
    overall = viability.get("overall", "unknown")
    icon = VERDICT_ICON.get(overall, "⚠️")
    labels = {
        "pass": "viável — passa em todos os critérios com limiar",
        "fail": "não viável — falha em pelo menos um critério",
        "unknown": "inconclusivo — faltam dados",
    }
    title = (
        f"# {machine['machine_id']} — {machine['cpu']['model']} · "
        f"{_fmt(machine['ram']['total_gb'])} GB · {machine['os']['name']}"
    )
    pieces = []
    if metrics.get("lat.worst_p95_ms") is not None:
        pieces.append(f"p95 {_fmt(metrics['lat.worst_p95_ms'])} ms")
    if metrics.get("lat.rps_max") is not None:
        pieces.append(f"{_fmt(metrics['lat.rps_max'])} req/s")
    if metrics.get("mem.peak_mb") is not None:
        pieces.append(
            f"pico {_fmt(metrics['mem.peak_mb'], 0)} MB "
            f"({_fmt(metrics.get('mem.peak_pct_ram'), 2)}% da RAM)"
        )
    if metrics.get("acc.worst_loss_pp") is not None:
        pieces.append(f"perda {_fmt(metrics['acc.worst_loss_pp'])} p.p.")
    key_numbers = " · ".join(pieces) if pieces else "sem métricas de destaque"
    return "\n".join(
        [
            "<!-- GERADO AUTOMATICAMENTE por jevbench report. Não editar. -->",
            "",
            title,
            "",
            f"**Veredito:** {icon} {labels.get(overall, labels['unknown'])}",
            "",
            f"**Números-chave:** {key_numbers}",
        ]
    )


def _run_sheet(run: dict, summary: dict) -> str:
    experiments = [
        run[name]
        for name in ("e1_compat", "e2_latency", "e3_memory", "e4_accuracy")
        if run.get(name)
    ]
    experiment = experiments[0] if experiments else None
    started = min(item["started_utc"] for item in experiments) if experiments else "n/d"
    finished = max(item["finished_utc"] for item in experiments) if experiments else "n/d"
    jev = experiment["jev"] if experiment else {}
    rows = [
        ["run_id", summary["run_id"]],
        ["início → fim (UTC)", f"{started} → {finished}"],
        ["variante", jev.get("variant", "n/d")],
        ["modelo (fingerprint)", (jev.get("model_sha256") or "n/d")[:12]],
        ["seed", experiment.get("seed", "n/d") if experiment else "n/d"],
        [
            "status",
            (run["e1_compat"] or {}).get("data", {}).get("status", "parcial"),
        ],
    ]
    return "## Ficha da coleta\n\n" + _table(["Campo", "Valor"], rows)


def render_report(run_dir: str | Path, notes: str | None = None) -> str:
    run = load_run(run_dir)
    summary = build_summary(run_dir)
    if notes is None:
        notes = read_notes(run_dir)
    parts = [
        _header(summary, run["machine"]),
        _run_sheet(run, summary),
        _machine(run["machine"]),
        _e1(run["e1_compat"]),
    ]

    parts.extend(
        [
            _latency(run["e2_latency"]),
            _factor_reading(run["e2_latency"]),
            _chart(run["e2_latency"]),
            _memory(run["e3_memory"]),
            _accuracy(run["e4_accuracy"]),
            _viability(summary),
            _traceability(run_dir),
        ]
    )
    if notes:
        parts.insert(len(parts) - 1, _notes(notes))
    parts = [part for part in parts if part]
    return "\n\n".join(parts) + "\n"


def _machine(machine: dict) -> str:
    cpu = machine["cpu"]
    rows = [
        ["CPU", cpu["model"]],
        ["Núcleos físicos / lógicos", f"{cpu['physical_cores']} / {cpu['logical_cores']}"],
        ["Flags relevantes", ", ".join(cpu.get("flags", [])[:8]) or "n/d"],
        ["AVX2", _fmt(cpu.get("avx2"))],
        ["Apple silicon", _fmt(cpu.get("apple_silicon"))],
        ["RAM", f"{_fmt(machine['ram']['total_gb'])} GB"],
        ["SO", f"{machine['os']['name']} {machine['os']['version']}"],
        ["Distribuição", machine["os"].get("distro") or "n/d"],
        ["Energia", (machine.get("power") or {}).get("state") or "n/d"],
        ["Governor / plano", (machine.get("power") or {}).get("plan") or "n/d"],
    ]
    return "## 1. Máquina\n\n" + _table(["Item", "Valor"], rows)


def _e1(e1: dict | None) -> str:
    if e1 is None:
        return "## 2. E1 — Compatibilidade\n\nnão coletado."
    data = e1["data"]
    health = data.get("health") or {}
    model_fingerprint = health.get("fingerprint") or health.get("model_sha256") or "n/d"
    rows = [
        ["Status", data.get("status")],
        ["Estágio da falha", data.get("failure_stage") or "—"],
        ["Erro", data.get("error") or "—"],
        ["Inicialização", f"{_fmt(data.get('startup_s'), 3)} s"],
        ["RSS ocioso", f"{_fmt(data.get('rss_idle_mb'))} MB"],
        ["Modelo (/health)", model_fingerprint[:12]],
    ]
    return "## 2. E1 — Compatibilidade\n\n" + _table(["Campo", "Valor"], rows)


def _traceability(run_dir: str | Path) -> str:
    root = Path(run_dir)
    rows = []
    for name in (
        "machine.json",
        "e1_compat.json",
        "e2_latency.json",
        "e3_memory.json",
        "e4_accuracy.json",
        "notes.md",
    ):
        path = root / name
        if path.exists():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
            rows.append([name, digest, path.stat().st_size])
    return "## Rastreabilidade\n\n" + _table(["Arquivo", "sha256", "Bytes"], rows)


def _latency(e2: dict | None) -> str:
    if e2 is None:
        return "## 3. E2 — Latência e vazão\n\nnão coletado."
    rows = []
    for scenario in sorted(e2["data"].get("scenarios", []), key=lambda item: item["key"]):
        summary = scenario.get("summary")
        if not summary:
            rows.append([scenario["key"], "erro", "—", "—", "—", "—", "—"])
            continue
        rows.append(
            [
                scenario["key"],
                summary["n"],
                _fmt(summary["p50"], 2),
                f"[{_fmt(scenario['median_ci95_ms'][0], 2)}, "
                f"{_fmt(scenario['median_ci95_ms'][1], 2)}]",
                _fmt(summary["p95"], 2),
                _fmt(summary["std"] / summary["mean"] if summary["mean"] else None, 3),
                _fmt(scenario.get("throughput_rps"), 2),
            ]
        )
    table = _table(
        ["Cenário", "n", "p50 (ms)", "IC95 p50", "p95 (ms)", "CV", "req/s"],
        rows,
    )
    return "## 3. E2 — Latência e vazão\n\n### 3.1 Resumo por cenário\n\n" + table


def _factor_reading(e2: dict | None) -> str:
    if e2 is None:
        return ""
    scenarios = {
        item["key"]: item
        for item in e2["data"].get("scenarios", [])
        if item.get("summary")
    }
    bullets = []
    p50s = [item["summary"]["p50"] for item in scenarios.values()]
    if p50s:
        worst_p95 = max(item["summary"]["p95"] for item in scenarios.values())
        bullets.append(
            f"Menor p50: {_fmt(min(p50s), 2)} ms; maior p95: {_fmt(worst_p95, 2)} ms."
        )
    distinct = scenarios.get("t2_short_q1_distinct")
    repeat = scenarios.get("t2_short_q1_repeat")
    if distinct and repeat:
        gain = distinct["summary"]["p50"] - repeat["summary"]["p50"]
        bullets.append(
            f"Texto repetido muda o p50 em {_fmt(gain, 2)} ms "
            f"({_fmt(gain / distinct['summary']['p50'] * 100, 1)}%)."
        )
    if not bullets:
        return ""
    listing = chr(10).join(f"- {line}" for line in bullets)
    return "### 3.2 Leitura dos fatores" + chr(10) * 2 + listing



def _chart(e2: dict | None) -> str:
    if e2 is None:
        return ""
    from jevbench.report.charts import latency_chart

    chart = latency_chart(e2)
    if not chart:
        return ""
    return "### 3.3 Gráfico\n\n" + chart


def _memory(e3: dict | None) -> str:
    if e3 is None:
        return "## 4. E3 — Memória\n\nnão coletado."
    rows = []
    for phase in e3["data"].get("phases", []):
        rows.append(
            [
                phase["name"],
                _fmt(phase["rss_mb"]),
                _fmt(phase.get("vendor_reference_mb")),
                _fmt(phase.get("delta_vs_vendor_mb")),
                _fmt(phase.get("pct_total_ram"), 2),
            ]
        )
    table = _table(
        ["Fase", "RSS (MB)", "Referência (MB)", "Delta (MB)", "% da RAM"],
        rows,
    )
    extra = (
        f"\n\nRAM livre: {_fmt(e3['data'].get('ram_free_gb_before'))} GB antes, "
        f"{_fmt(e3['data'].get('ram_free_gb_after'))} GB depois."
    )
    return "## 4. E3 — Memória\n\n" + table + extra


def _accuracy(e4: dict | None) -> str:
    if e4 is None:
        return "## 5. E4 — Precisão e quantização\n\nnão coletado."
    rows = []
    for variant in e4["data"].get("variants", []):
        by_category = variant.get("by_category", {})
        rows.append(
            [
                variant["variant"],
                variant["n"],
                _fmt(variant["accuracy"], 3),
                f"[{_fmt(variant['accuracy_ci95'][0], 3)}, "
                f"{_fmt(variant['accuracy_ci95'][1], 3)}]",
                _fmt(by_category.get("stated_fact", {}).get("accuracy"), 3),
                _fmt(by_category.get("computation", {}).get("accuracy"), 3),
            ]
        )
    variants = _table(
        ["Variante", "n", "Acurácia", "IC95 Wilson", "stated_fact", "computation"],
        rows,
    )
    comparisons = []
    for item in e4["data"].get("comparisons", []):
        comparisons.append(
            [
                item["a"],
                item["b"],
                _fmt(item.get("mean_abs_diff_p"), 3),
                _fmt(item.get("loss_pp"), 1),
                _fmt(item.get("p_value"), 3),
            ]
        )
    comparison_table = (
        _table(
            ["A", "B", "Dif. média |P(sim)|", "Perda (p.p.)", "McNemar p"],
            comparisons,
        )
        if comparisons
        else "_Nenhuma comparação: apenas uma variante de quantização foi medida._"
    )
    determinism = e4["data"].get("determinism")
    deterministic = "não verificado"
    if determinism:
        deterministic = (
            f"n={determinism['n']}, máx. diferença {determinism['max_abs_diff']}, "
            f"divergências {determinism['mismatches']}"
        )
    return (
        "## 5. E4 — Precisão e quantização\n\n"
        "> A acurácia não depende do hardware; esta seção também verifica o determinismo.\n\n"
        "### 5.1 Acurácia por variante\n\n"
        + variants
        + "\n\n### 5.2 Comparações\n\n"
        + comparison_table
        + f"\n\nDeterminismo: {deterministic}."
    )


def _viability(summary: dict) -> str:
    from jevbench.report.summary import THRESHOLDS

    metrics = summary["metrics"]
    viability = summary["viability"]
    rows = [
        ["Compatibilidade", "E1 ok", _fmt(viability.get("compatibility"))],
        [
            "Latência",
            f"p95 < {THRESHOLDS['latency_p95_ms']:.0f} ms",
            f"{_fmt(metrics.get('lat.worst_p95_ms'), 2)} ms",
        ],
        [
            "Memória",
            f"pico < {THRESHOLDS['memory_pct_ram']:.0f}% da RAM",
            f"{_fmt(metrics.get('mem.peak_pct_ram'), 2)}%",
        ],
        [
            "Precisão",
            f"perda <= {THRESHOLDS['accuracy_loss_pp']:.0f} p.p.",
            f"{_fmt(metrics.get('acc.worst_loss_pp'), 1)} p.p.",
        ],
    ]
    enriched = [
        [criterion, limit, value, VERDICT_ICON.get(viability.get(key), "⚠️")]
        for (criterion, limit, value), key in zip(
            rows,
            ("compatibility", "latency", "memory", "accuracy"),
            strict=True,
        )
    ]
    table = _table(["Critério", "Limiar", "Valor", "Situação"], enriched)
    overall = viability.get("overall", "unknown")
    return (
        "## 6. Viabilidade\n\n"
        + table
        + f"\n\n**Resultado geral:** {VERDICT_ICON.get(overall, '⚠️')} {overall}."
    )


def _notes(text: str) -> str:
    quoted = chr(10).join(f"> {line}" for line in text.splitlines())
    return "## Observações do operador" + chr(10) * 2 + quoted
