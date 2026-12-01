import pytest

from jevbench.experiments.e4_accuracy import (
    VARIANTS,
    accuracy_summary,
    compare_variants,
    determinism_check,
    extract_p_yes,
    mcnemar_between,
    parity_and_loss,
    select_variant,
    variant_model_dir,
)


def predictions(correctness, p_values=None, category="stated_fact"):
    p_values = p_values or [0.9 if value else 0.1 for value in correctness]
    return [
        {
            "id": f"q-{index:04d}",
            "category": category,
            "p_yes": p_yes,
            "pred": p_yes >= 0.5,
            "correct": correct,
        }
        for index, (correct, p_yes) in enumerate(zip(correctness, p_values, strict=True), start=1)
    ]


def test_variants_are_known_and_model_dir_is_derived(tmp_path):
    assert set(VARIANTS) == {"openvino_int8", "gguf_q8_0", "gguf_q4_k_m"}
    (tmp_path / "gguf-q8_0").mkdir()
    assert variant_model_dir(tmp_path, "gguf_q8_0") == tmp_path / "gguf-q8_0"
    # The OpenVINO release extracts its files at the model folder's root.
    assert variant_model_dir(tmp_path, "openvino_int8") == tmp_path
    with pytest.raises(FileNotFoundError):
        variant_model_dir(tmp_path, "gguf_q4_k_m")
    with pytest.raises(ValueError):
        select_variant("nope")


def test_extract_p_yes_accepts_known_shapes():
    assert extract_p_yes({"answers": {"q0": {"type": "noul", "noul": 0.8}}}) == 0.8
    assert extract_p_yes({"questions": [{"p_yes": 0.8}]}) == 0.8
    assert extract_p_yes({"p_yes": 0.2}) == 0.2
    with pytest.raises(KeyError):
        extract_p_yes({"other": 1})


def test_accuracy_summary_uses_wilson_interval():
    result = accuracy_summary(predictions([True, True, False, True]))
    assert result["n"] == 4
    assert result["accuracy"] == 0.75
    assert result["accuracy_ci95"][0] < 0.75 < result["accuracy_ci95"][1]


def test_parity_and_loss_direction():
    a = predictions([True, True, False, True], [0.9, 0.8, 0.4, 0.7])
    b = predictions([True, False, False, True], [0.8, 0.6, 0.3, 0.9])
    result = parity_and_loss(a, b)
    assert result["loss_pp"] == 25.0
    assert result["mean_abs_diff_p"] == pytest.approx(0.15, abs=1e-4)


def test_mcnemar_between_counts_discordant_pairs():
    a = predictions([True, True, False, False])
    b = predictions([False, True, True, False])
    result = mcnemar_between(a, b)
    assert result["b"] == 1
    assert result["c"] == 1
    assert result["p_value"] == pytest.approx(0.4795, abs=1e-4)


def test_compare_variants_and_determinism():
    a = predictions([True, False], [0.9, 0.1])
    b = predictions([True, False], [0.9, 0.1])
    assert compare_variants(a, b)["loss_pp"] == 0.0
    assert determinism_check(a, b)["deterministic"] is True
    c = predictions([True, False], [0.899999, 0.1])
    assert determinism_check(a, c)["deterministic"] is False
