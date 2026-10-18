"""Next-question selection: ask the highest-impact open question first.

Rule-pack order breaks ties between questions with the same decision impact, and
only those that would resolve an open gate or amount are asked. Skipped questions stay
unknown and are never asked again in this flow; skipping never implies an exclusion.
"""

from __future__ import annotations

from typing import Any

from decision import evidence
from decision.answers import REGISTRY, AnswerType
from decision.assessment import IMPACT_ORDER, Dependencies, question_impacts
from decision.envelope import envelope

# Copy only: the asking order is the explicit IMPACT_ORDER tuple, never this dict's order.
IMPACT_NOTES = {
    "changes_plan": "Your answer could change which three we recommend.",
    "changes_amount": "Your answer could change the amounts we show.",
    "completes_evidence": "Your answer would help settle the evidence for this plan.",
}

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
    missing = question_impacts(request, deps)
    questions = sorted(  # stable: rule-pack order breaks ties
        deps.rules.questions(),
        key=lambda spec: IMPACT_ORDER.index(missing.get(spec.id, IMPACT_ORDER[-1])),
    )
    for spec in questions:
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
            "decision_impact": missing[spec.id],
            "impact_note": IMPACT_NOTES[missing[spec.id]],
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
    return envelope(data, degraded=evidence.degraded(sources), provenance=sources)
