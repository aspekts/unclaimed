"""Next-question selection: ask the highest-impact open question first.

Rule-pack order breaks ties between questions with the same decision impact, and
only those that would resolve an open gate or amount are asked. Skipped questions stay
unknown and are never asked again in this flow; skipping never implies an exclusion.
Supplied answers are replayed in asking order, and any the replay no longer reaches are
reported as stale and ignored (ADR 0014).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from decision import evidence
from decision.answers import REGISTRY, AnswerType
from decision.assessment import IMPACT_ORDER, Dependencies, question_impacts
from decision.envelope import envelope
from decision.rules.types import QuestionSpec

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


@dataclass(frozen=True)
class Dialogue:
    """The follow-up dialogue replayed from the supplied answers (ADR 0014)."""

    request: dict[str, Any]  # the request with stale answers and skips removed
    settled: tuple[str, ...]  # answered and skipped questions the replay used, in asking order
    stale: tuple[str, ...]  # supplied answers and skips the replay never reached


def _select(
    request: dict[str, Any], deps: Dependencies, passed: set[str]
) -> tuple[QuestionSpec, str] | None:
    """The highest-impact open question not in `passed`, with its impact."""
    impacts = question_impacts(request, deps)
    questions = sorted(  # stable: rule-pack order breaks ties
        deps.rules.questions(),
        key=lambda spec: IMPACT_ORDER.index(impacts.get(spec.id, IMPACT_ORDER[-1])),
    )
    for spec in questions:
        if spec.id not in impacts or spec.id in passed or spec.id not in REGISTRY:
            continue
        if REGISTRY[spec.id].kind == "catalogue_id" and not spec.choices:
            continue  # no reviewed catalogue to choose from yet
        return spec, impacts[spec.id]
    return None


def settle(request: dict[str, Any], deps: Dependencies) -> Dialogue:
    """Replay the dialogue from no answers, applying each supplied answer or skip it reaches.

    A question nobody has answered is passed over as unknown, so later answers can still be
    reached. Supplied answers and skips the replay never reaches are stale: on this path they
    are never asked. Only the rule pack's questions form the dialogue; other registry answers,
    and null answers (unknown, like no answer), are left as they are.
    """
    facts = request["facts"]
    dialogue = {spec.id for spec in deps.rules.questions()}
    answers = {
        a["question_id"]: a
        for a in facts.get("answers", [])
        if a["question_id"] in dialogue and a["value"] is not None
    }
    skipped = [q for q in request.get("skipped_question_ids", []) if q in dialogue]
    kept_answers = [a for a in facts.get("answers", []) if a["question_id"] not in answers]
    walk = {**request, "facts": {**facts, "answers": kept_answers}}
    if "skipped_question_ids" in request:
        walk["skipped_question_ids"] = [
            q for q in request["skipped_question_ids"] if q not in dialogue
        ]
    settled: list[str] = []
    passed: set[str] = set()
    while (selected := _select(walk, deps, passed)) is not None:
        question = selected[0].id
        passed.add(question)
        if question in answers:
            kept_answers.append(answers[question])
        elif question in skipped:
            walk["skipped_question_ids"].append(question)
        else:
            continue  # unanswered: unknown for now, asked once the replay is done
        settled.append(question)
    stale = [q for q in [*answers, *skipped] if q not in passed]
    return Dialogue(walk, tuple(settled), tuple(stale))


def next_question(request: dict[str, Any], deps: Dependencies) -> dict[str, Any]:
    dialogue = settle(request, deps)
    data: dict[str, Any] = {"complete": True, "question": None}
    if selected := _select(dialogue.request, deps, set(dialogue.settled)):
        data = {"complete": False, "question": _question(*selected)}
    data["settled_question_ids"] = list(dialogue.settled)
    data["stale_question_ids"] = list(dialogue.stale)
    return _respond(data, deps)


def _question(spec: QuestionSpec, impact: str) -> dict[str, Any]:
    answer_type, choices, unit, minimum, maximum = _answer_type(
        REGISTRY[spec.id], spec.id, spec.choices
    )
    question = {
        "id": spec.id,
        "prompt": spec.prompt,
        "why": spec.why,
        "decision_impact": impact,
        "impact_note": IMPACT_NOTES[impact],
        "answer_type": answer_type,
        "choices": choices,
        "can_skip": spec.can_skip,
    }
    if answer_type == "integer":
        question |= {"unit": unit, "minimum": minimum, "maximum": maximum}
    return question


def _respond(data: dict[str, Any], deps: Dependencies) -> dict[str, Any]:
    sources = list(deps.rules.sources())
    return envelope(data, degraded=evidence.degraded(sources), provenance=sources)
