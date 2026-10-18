# 0014: Engine-pruned follow-up dialogue

Status: accepted implementation, 18 October 2026. Builds on [ADR 0013](0013-question-decision-impact.md)'s ordering; adds a contract note to [ADR 0011](0011-q3-trace-contract.md).

## Context

`POST /v1/questions/next` is stateless. It returns the highest-impact open question and ignores answered and skipped ones. It cannot say whether a supplied answer still matters. A user who goes back and changes an earlier answer or fact can leave answers behind that the engine would no longer ask:

- a second student exception after the first one already passed the gate;
- student funding after the exception that opened it was changed to "no";
- the adult count after "everyone is a full-time student";
- the band after a typed council-tax figure.

The web app could not see these dependencies, so it kept answers consistent by wiping them. Any fact change cleared every follow-up, and any answer change truncated every later one, including independent answers (frontend critique N-7). Leftover answers can also change an assessment. In `council_tax_route`, "everyone is a student" plus a leftover adult count of 2 gives no discount instead of the exemption.

Policy relevance belongs to the engine (ADR 0010; frontend.md). A shared declarative schema would copy predicate logic into a second format and drift from the dated rules.

## Decision

**Replay.** For every request the engine replays the follow-up dialogue from no answers (`decision.questions.settle`):

1. Select the next question exactly as `/v1/questions/next` does (ADR 0013 ordering), excluding questions already passed.
2. If the request answers it, apply the answer. If the request skips it, record the skip. Either way the question is **settled**.
3. If neither, pass it over as unknown and carry on, so later answers that don't depend on it are still reached.
4. Stop when no open question remains.

Supplied answers and skips the replay never reaches are **stale**. They are removed before the next question is chosen.

**Scope.**
- The dialogue is the rule pack's `questions` list.
- Answers to other registry questions are left as they are, never settled or stale. An example is `bus-eligible-spend-annual-pence`, which no rule asks.
- So are null answers: null means unknown, the same as no answer.

**Contract** (OpenAPI 0.6.0). `NextQuestion` requires two new fields:
- `settled_question_ids`: the settled questions, in the order the engine would ask them.
- `stale_question_ids`: supplied answers or skips that no longer apply. They were ignored, and clients should drop them.

Requests are unchanged. `NextQuestion` rejects unknown properties, so this is a breaking response change for strict validators, and the minor version is bumped as for 0.4.0 and 0.5.0.

**Semantics.**
- Stale means only that the replay didn't reach the question. It is not a judgement that the answer was wrong.
- Skips keep their meaning: a reached skip settles the question as unknown and never implies exclusion. A stale skip is dropped silently.
- A question that becomes relevant again is asked afresh. The client must not prefill it from a dropped answer (product decision Q5).
- `completes_evidence` questions stay in the dialogue and are asked last (Q2). Replay reaches them like any other question, so they're stale only when no gate needs them.

**Frontend consequence.**
- Clients send every answer they hold and drop what comes back as stale.
- They no longer need to clear answers on fact changes or truncate later answers on an answer change. That retires the N-7 trade-off.
- Back, forward and review can follow `settled_question_ids` without another request.

**ADR 0011.** These lists repeat the client's own question IDs. They are not a predicate trace and expose no evaluated rule outcome.

**Assessments.** `/v1/assessments` applies the same replay before assessing, so stale answers are ignored whatever the client sends (product decision Q3). A fixed assumption note discloses ignored answers without repeating values. A supplied council-tax figure, including zero, wins over a band answer (Q4); the dated band snapshot is used only when the figure is absent.

## Why replay

- **Leave-one-out** (an answer is stale if removing it leaves the questions unchanged) marks two answers that are each redundant given the other as both stale. For example, a dependent child and a disability exception each lift the UC student exclusion.
- **Recording which answers predicates read** depends on order and over-reports: `council_tax_route` always reads both route answers.

Replay is idempotent by construction. Stale answers never enter the walk, so replaying the pruned request takes the same steps. It also uses exactly the ordering the endpoint uses.

Replay only reaches questions that appear in some evaluation's `missing`. A question a rule reads but never lists as missing would always be pruned as stale. `tests/test_question_flow.py` checks that every dialogue question any rule reads is asked on some path.

## Cost

Replay evaluates the pre-calculation context once per reached question, plus once for the final choice: at most the length of the pack's question list plus one, currently eleven. PolicyEngine is never called.

`scripts/measure_questions.py` adds an `alex_answered_replay` group (every exception and the broadband spend answered). On an M2 laptop under other load, every group stays in single-digit milliseconds at p50 (#63 records before and after). That is far inside the 5 s request deadline.

## Consequences

- `tests/test_question_flow.py` walks every yes/no/skip path for each persona on both rule packs, then edits each earlier answer. It checks that:
  - every supplied dialogue ID is settled or stale, never both;
  - replay is idempotent;
  - the next question is never a supplied one;
  - the walk is no longer than the pack's question list.
- Named regressions cover redundant answers, re-enabling a pruned question, the route answers, band versus typed bill, settled gates, and the CTR student exception.
- Rule changes that add a gate must name its questions in `missing`, or their answers will be pruned.
