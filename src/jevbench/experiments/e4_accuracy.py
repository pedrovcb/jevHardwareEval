"""E4: accuracy and parity across quantization variants."""

from __future__ import annotations

from pathlib import Path

DEFAULT_REFERENCE = "gguf_q8_0"

VARIANTS = {
    "openvino_int8": {"model_subdir": "openvino-int8", "runtime": "openvino"},
    "gguf_q8_0": {"model_subdir": "gguf-q8_0", "runtime": "llama.cpp"},
    "gguf_q4_k_m": {"model_subdir": "gguf-q4_k_m", "runtime": "llama.cpp"},
}


def select_variant(name: str) -> dict:
    """Return the configuration of a quantization variant.

    How the binary selects a variant is still [VERIFICAR]; the mapping lives
    here so it can be adjusted in one place.
    """
    try:
        return VARIANTS[name]
    except KeyError as exc:
        raise ValueError(f"unknown variant: {name}") from exc


def variant_model_dir(base_dir: str | Path, name: str) -> Path:
    """Return the model folder for a variant.

    The OpenVINO release extracts its files at the root of the model folder,
    while the GGUF variants live in per-variant subfolders.  A missing GGUF
    folder is an error: silently measuring another variant would be worse.
    """
    base = Path(base_dir)
    subdir = select_variant(name)["model_subdir"]
    candidate = base / subdir
    if candidate.is_dir():
        return candidate
    if name == "openvino_int8":
        return base
    raise FileNotFoundError(f"model folder for variant {name} not found: {candidate}")


def load_questions(path: str | Path) -> list[dict]:
    import json

    questions = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                questions.append(json.loads(line))
    return questions


def load_texts_by_ref(data_dir: str | Path) -> dict[str, str]:
    root = Path(data_dir) / "texts"
    return {path.stem: path.read_text(encoding="utf-8") for path in sorted(root.glob("*.txt"))}


def extract_p_yes(payload: dict) -> float:
    """Read P(yes) from a Jev response, isolating the [VERIFICAR] format."""
    from jevbench.client import extract_noul

    return extract_noul(payload, "q0")


def collect_predictions(client, texts: dict[str, str], questions: list[dict]) -> list[dict]:
    predictions = []
    for question in questions:
        state = texts[question["text_ref"]]
        elapsed_ms, payload = client.decide(state, [question["question"]])
        p_yes = extract_p_yes(payload)
        predicted = p_yes >= 0.5
        predictions.append(
            {
                "id": question["id"],
                "category": question["category"],
                "p_yes": p_yes,
                "pred": predicted,
                "correct": predicted == question["label"],
                "elapsed_ms": round(elapsed_ms, 3),
            }
        )
    return predictions


def accuracy_summary(predictions: list[dict]) -> dict:
    from jevbench.stats import wilson_interval

    if not predictions:
        raise ValueError("no predictions")

    def subset_accuracy(subset: list[dict]) -> dict:
        n = len(subset)
        k = sum(1 for item in subset if item["correct"])
        return {
            "n": n,
            "accuracy": k / n,
            "accuracy_ci95": [round(value, 4) for value in wilson_interval(k, n)],
        }

    overall = subset_accuracy(predictions)
    categories = sorted({item["category"] for item in predictions})
    by_category = {
        category: subset_accuracy([item for item in predictions if item["category"] == category])
        for category in categories
    }
    return {
        "n": overall["n"],
        "accuracy": overall["accuracy"],
        "accuracy_ci95": overall["accuracy_ci95"],
        "by_category": by_category,
    }


def align_predictions(a: list[dict], b: list[dict]) -> tuple[list[dict], list[dict]]:
    by_id_a = {item["id"]: item for item in a}
    by_id_b = {item["id"]: item for item in b}
    common = sorted(set(by_id_a) & set(by_id_b))
    if not common:
        raise ValueError("no common questions between predictions")
    return [by_id_a[key] for key in common], [by_id_b[key] for key in common]


def parity_and_loss(a: list[dict], b: list[dict]) -> dict:
    from jevbench.stats import mean_abs_diff

    aligned_a, aligned_b = align_predictions(a, b)
    accuracy_a = sum(1 for item in aligned_a if item["correct"]) / len(aligned_a)
    accuracy_b = sum(1 for item in aligned_b if item["correct"]) / len(aligned_b)
    return {
        "n": len(aligned_a),
        "mean_abs_diff_p": round(
            mean_abs_diff(
                [item["p_yes"] for item in aligned_a],
                [item["p_yes"] for item in aligned_b],
            ),
            4,
        ),
        "loss_pp": round((accuracy_a - accuracy_b) * 100, 2),
    }


def mcnemar_between(a: list[dict], b: list[dict]) -> dict:
    from jevbench.stats import mcnemar

    aligned_a, aligned_b = align_predictions(a, b)
    a_only = sum(
        1
        for x, y in zip(aligned_a, aligned_b, strict=True)
        if x["correct"] and not y["correct"]
    )
    b_only = sum(
        1
        for x, y in zip(aligned_a, aligned_b, strict=True)
        if y["correct"] and not x["correct"]
    )
    result = mcnemar(a_only, b_only)
    result["p_value"] = round(float(result["p_value"]), 6)
    return result


def compare_variants(a: list[dict], b: list[dict]) -> dict:
    comparison = parity_and_loss(a, b)
    comparison.update(mcnemar_between(a, b))
    return comparison


def determinism_check(a: list[dict], b: list[dict], tolerance: float = 1e-6) -> dict:
    aligned_a, aligned_b = align_predictions(a, b)
    differences = [
        abs(float(x["p_yes"]) - float(y["p_yes"]))
        for x, y in zip(aligned_a, aligned_b, strict=True)
    ]
    mismatches = sum(1 for difference in differences if difference > tolerance)
    return {
        "n": len(differences),
        "max_abs_diff": round(max(differences), 8),
        "mismatches": mismatches,
        "deterministic": mismatches == 0,
    }


def run_e4(
    machine_id: str,
    binary: str,
    data_dir,
    model_dir: str | None = None,
    variants: list[str] | None = None,
    reference: str | None = DEFAULT_REFERENCE,
    port: int = 8017,
    seed: int = 42,
    timeout: float = 30.0,
    run_id: str | None = None,
    start_fn=None,
    stop_fn=None,
    client_cls=None,
    reference_predictions: list[dict] | None = None,
) -> dict:
    from pathlib import Path

    from jevbench.client import JevClient
    from jevbench.experiments import make_envelope, new_run_id, utc_now
    from jevbench.process import start_server, stop_server

    start_fn = start_fn or start_server
    stop_fn = stop_fn or stop_server
    client_cls = client_cls or JevClient
    run_id = run_id or new_run_id()
    started_utc = utc_now()
    questions = load_questions(Path(data_dir) / "questions.jsonl")
    texts = load_texts_by_ref(data_dir)
    names = variants or list(VARIANTS)
    if not names:
        raise ValueError("at least one variant is required")
    reference = reference or names[0]
    if reference not in names:
        reference = names[0]

    variant_results = []
    for name in names:
        model_path = variant_model_dir(model_dir, name) if model_dir else None
        proc = None
        try:
            proc, _health = start_fn(binary, model_path, None, port, timeout)
            client = client_cls(base_url=f"http://127.0.0.1:{port}", timeout=timeout)
            try:
                predictions = collect_predictions(client, texts, questions)
            finally:
                client.close()
        finally:
            if proc is not None:
                stop_fn(proc)
        accuracy = accuracy_summary(predictions)
        variant_results.append({"variant": name, **accuracy, "predictions": predictions})

    reference_result = next(item for item in variant_results if item["variant"] == reference)
    comparisons = []
    for item in variant_results:
        if item["variant"] == reference:
            continue
        comparison = compare_variants(reference_result["predictions"], item["predictions"])
        comparison.update({"a": reference, "b": item["variant"]})
        comparisons.append(comparison)

    data = {
        "reference": reference,
        "variants": variant_results,
        "comparisons": comparisons,
        "determinism": None,
    }
    if reference_predictions is not None:
        data["determinism"] = determinism_check(
            reference_predictions, reference_result["predictions"]
        )

    config = {"reference": reference, "variants": names, "timeout_s": timeout, "seed": seed}
    jev = {"binary_version": None, "model_sha256": None, "variant": reference}
    return make_envelope("e4_accuracy", machine_id, run_id, seed, config, jev, started_utc, data)
