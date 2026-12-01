"""Minimal HTTP client for the Jev decision server.

The wire format is TypeSafe Jev's (``jevos-v5``): ``POST /v1/systemone`` takes a
``model``, a ``state`` and a dictionary of named questions; a ``noul`` question
returns the probability of "yes" under ``answers.<id>.noul``.  The translation
from the benchmark's internal question shape lives in ``build_question`` so it
stays cheap to adjust when the vendor API changes.
"""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:8017"
DEFAULT_MODEL = "jev-latest"

# Internal names used by the experiments -> wire tags accepted by the server.
_QUESTION_TYPES = {
    "yesno": "noul",
    "yes/no": "noul",
    "boolean": "noul",
    "bool": "noul",
    "noul": "noul",
    "choice": "choice",
    "score": "score",
}


def build_question(q: str | dict[str, Any]) -> dict[str, Any]:
    """Translate one internal question into the Jev wire format."""
    if isinstance(q, str):
        return {"type": "noul", "instructions": q}
    raw_type = str(q.get("type", "noul")).lower()
    try:
        question_type = _QUESTION_TYPES[raw_type]
    except KeyError as exc:
        raise ValueError(f"unknown question type: {q.get('type')!r}") from exc

    question: dict[str, Any] = {"type": question_type}
    instructions = q.get("instructions", q.get("question", q.get("text", "")))
    if instructions:
        question["instructions"] = instructions
    if q.get("criteria") is not None:
        question["criteria"] = q["criteria"]
    return question


def build_questions(
    questions: list[str | dict[str, Any]] | dict[str, str | dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Build the named ``questions`` object the server expects.

    A list receives stable ids ``q0``, ``q1``...; a dict keeps its keys.
    """
    if isinstance(questions, dict):
        items = questions.items()
    else:
        items = ((f"q{index}", question) for index, question in enumerate(questions))
    return {str(qid): build_question(question) for qid, question in items}


def extract_noul(payload: dict[str, Any], qid: str = "q0") -> float:
    """Read P(yes) for ``qid`` from a Jev answer, with a legacy fallback."""
    answers = payload.get("answers")
    if isinstance(answers, dict):
        answer = answers.get(qid)
        if isinstance(answer, dict):
            for key in ("noul", "p_yes", "probability", "score"):
                if key in answer:
                    return float(answer[key])
        elif isinstance(answer, (int, float)):
            return float(answer)

    # Older/simplified shapes kept for fixtures and third-party servers.
    questions = payload.get("questions")
    if isinstance(questions, list) and questions:
        first = questions[0]
        if isinstance(first, dict) and "p_yes" in first:
            return float(first["p_yes"])
    for key in ("p_yes", "probability", "score"):
        if key in payload:
            return float(payload[key])
    raise KeyError(f"could not find P(yes) in response keys: {sorted(payload)}")


class JevClient:
    """Persistent HTTP client so TCP handshakes stay out of the measurements."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
    ) -> None:
        key = api_key if api_key is not None else os.environ.get("JEV_API_KEY")
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        self.model = model
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"), timeout=timeout, headers=headers
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "JevClient":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def health(self) -> dict[str, Any]:
        response = self._client.get("/health")
        response.raise_for_status()
        return response.json()

    def decide(
        self,
        state: str,
        questions: list[str | dict[str, Any]] | dict[str, str | dict[str, Any]],
        timeout: float | None = None,
    ) -> tuple[float, dict[str, Any]]:
        payload = {
            "model": self.model,
            "state": state,
            "questions": build_questions(questions),
        }
        started = time.perf_counter()
        response = self._client.post("/v1/systemone", json=payload, timeout=timeout)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        response.raise_for_status()
        return elapsed_ms, response.json()
