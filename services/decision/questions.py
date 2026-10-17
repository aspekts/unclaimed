"""Next-question selection: ask the gate that blocks a conclusion before any amount.

Questions come from the rule pack in its priority order (student exceptions first), and
only those that would resolve an open gate or amount are asked. Skipped questions stay
unknown and are never asked again in this flow; skipping never implies an exclusion.
"""

from __future__ import annotations

from typing import Any

from decision.answers import REGISTRY, AnswerType
from decision.assessment import Dependencies, missing_questions
from decision.envelope import envelope

UNITS = {"-pence": "pence", "-hours-weekly": "hours"}


def _answer_type(answer: AnswerType, question_id: str, choices: tuple[str, ...]):
    """Q4 question type for a registry entry: (answer_type, choices, unit, minimum, maximum)."""
    match answer.kind:
        case "integer":
            unit = next((u for suffix, u in UNITS.items() if question_id.endswith(suffix)), "count")
            return "integer", [], unit, 0, answer.maximum
        case "choice":
            return "choice", list(answer.choices), None, None, None
        case "catalogue_id":
            return "id", list(choices), None, None, None
        case kind:
            return kind, [], None, None, None


def next_question(request: dict[str, Any], deps: Dependencies) -> dict[str, Any]:
    facts = request["facts"]
    settled = {a["question_id"] for a in facts.get("answers", []) if a["value"] is not None}
    settled |= set(request.get("skipped_question_ids", []))
    missing = missing_questions(request, deps)
    for spec in deps.rules.questions():
        if spec.id not in missing or spec.id in settled or spec.id not in REGISTRY:
            continue
        answer_type, choices, unit, minimum, maximum = _answer_type(
            REGISTRY[spec.id], spec.id, spec.choices
        )
        if answer_type == "id" and not choices:
            continue  # no reviewed catalogue to choose from yet
        question = {
            "id": spec.id,
            "prompt": spec.prompt,
            "why": spec.why,
            "answer_type": answer_type,
            "choices": choices,
            "can_skip": spec.can_skip,
        }
        if answer_type == "integer":
            question |= {"unit": unit, "minimum": minimum, "maximum": maximum}
        return _respond({"complete": False, "question": question}, deps)
    return _respond({"complete": True, "question": None}, deps)


def _respond(data: dict[str, Any], deps: Dependencies) -> dict[str, Any]:
    sources = list(deps.rules.sources())
    degraded = any(s["badge"] in {"synthetic", "stale", "conflict"} for s in sources)
    return envelope(data, degraded=degraded, provenance=sources)
