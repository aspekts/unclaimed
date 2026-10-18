"""Typed answer registry for facts.answers (docs/decision-engine.md#typed-answer-registry).

Null always means unknown. Curated catalogue IDs are checked by pattern only until
Kay's reviewed catalogues land; an ID passing this check proves nothing about eligibility.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from decision.catalogue import ENTITLEMENT_IDS

MAX_PENCE = 100_000_000
_CATALOGUE_ID = re.compile(r"^[a-z0-9-]{1,80}$")


@dataclass(frozen=True)
class AnswerType:
    kind: str  # boolean | date | integer | choice | catalogue_id
    maximum: int | None = None
    choices: tuple[str, ...] = ()

    def accepts(self, value: object) -> bool:
        if value is None:
            return True
        match self.kind:
            case "boolean":
                return isinstance(value, bool)
            case "date":
                return isinstance(value, str) and _is_iso_date(value)
            case "integer":
                return _is_whole(value) and 0 <= value <= (self.maximum or MAX_PENCE)
            case "choice" | "catalogue_id":
                if not isinstance(value, str):
                    return False
                return value in self.choices if self.choices else bool(_CATALOGUE_ID.match(value))
        return False


def _is_whole(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return False
    return float(value).is_integer()


def _is_iso_date(value: str) -> bool:
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


BOOLEAN = AnswerType("boolean")
DATE = AnswerType("date")
PENCE = AnswerType("integer", MAX_PENCE)
CATALOGUE_ID = AnswerType("catalogue_id")

# SSI 2021/249 reg 20(3)(c)-(j), one choice per exception so each can be read on its own.
# Choice values are the copy shown to users; the Glasgow pack lists the same choices.
NO_CTR_EXCEPTION = "None of these"
CTR_OTHER_EXCEPTIONS = (
    "You or your partner get PIP, Adult Disability Payment, DLA, Attendance Allowance or a "
    "similar disability benefit, or are registered blind",
    "You have been assessed as unable to work, or as having limited capability for work, for "
    "at least 28 weeks in a row",
    "You are under 21 (or turned 21 during your course) and your course is not higher "
    "education, such as a degree",
    "A council has placed a child with you and you have no partner",
    "Your partner is also a full-time student and is responsible for a child",
    "You get extra student support because you are deaf",
    NO_CTR_EXCEPTION,
)

REGISTRY: dict[str, AnswerType] = {
    **dict.fromkeys(
        [
            "student-dependent-child",
            "student-disability-exception",
            "other-student-uc-exception",
            "student-limited-capability-before-course",
            "scp-income-based-jsa-held",
            "scp-claimant-sole-named-benefit",
            "council-tax-liable",
            "all-occupants-full-time-students",
            "railcard-already-held",
            "qualifying-benefit-awarded",
            "hc2-already-held",
            "hardship-evidence-available",
        ],
        BOOLEAN,
    ),
    **dict.fromkeys(["student-course-start", "student-course-end", "lisa-opened-date"], DATE),
    **dict.fromkeys(
        [
            "student-funding-annual-pence",
            "household-other-income-annual-pence",
            "rail-eligible-fares-annual-pence",
            "railcard-price-pence",
            "bus-eligible-spend-annual-pence",
            "lisa-contribution-annual-pence",
            "help-to-save-monthly-pence",
            "broadband-current-monthly-pence",
            "broadband-exit-cost-pence",
        ],
        PENCE,
    ),
    "non-disregarded-adult-count": AnswerType("integer", 10),
    "caring-hours-weekly": AnswerType("integer", 168),
    "council-tax-band": AnswerType("choice", choices=tuple("ABCDEFGH")),
    "student-ctr-other-exception": AnswerType("choice", choices=CTR_OTHER_EXCEPTIONS),
    "savings-purpose": AnswerType(
        "choice", choices=("first-home", "retirement", "emergency", "other")
    ),
    "qualifying-benefit-id": AnswerType("choice", choices=tuple(sorted(ENTITLEMENT_IDS))),
    **dict.fromkeys(
        [
            "energy-supplier-id",
            "broadband-provider-id",
            "university-id",
            "course-id",
            "residency-category",
        ],
        CATALOGUE_ID,
    ),
}
