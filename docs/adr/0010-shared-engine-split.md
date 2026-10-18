# 0010: Shared decision engine split and hybrid rule pack

Status: accepted. Marcus and Kay agreed the split verbally; Marcus chose the hybrid rule pack, 17 October 2026. Resolves the shared-engine question left open in ADRs 0007 and 0009 (decision 11). The frontend workstream split is unaffected and still open.

## Ownership

The boundary is the code interface, not a module list: `decision/rules/types.py` (`RulePack`) and `integration/sources/types.py` (source ports).

| Area | Owner | Code |
| --- | --- | --- |
| Orchestration: student-gate → PE input plan, liability sequencing, scenario batching, first-year valuation | Marcus | `decision/assessment.py`, `integration/policyengine/household.py` |
| Portfolio enumeration, ranking and interactions | Marcus | `decision/portfolio.py` |
| Question selection | Marcus | `decision/questions.py` |
| Reconciliation behaviour, headline and degraded/error mapping | Marcus | `decision/assessment.py` |
| Validation, OpenAPI and the typed answer registry (Q4) | Marcus | `api/openapi.yaml`, `decision/validation.py`, `decision/answers.py` |
| PE adapter, metadata, parity and recordings | Marcus | `integration/policyengine/` |
| Reviewed rule pack: entitlement metadata, predicates, question wording and priority, public rule definitions | Kay | `data/rules/`, `decision/rules/` (excluding `types.py`) |
| Rule-pack loading and data validation | Kay | `decision/rules/loader.py` (first version written by Marcus as a working example) |
| Geography, band-bill and offer adapters | Kay | `integration/sources/` (excluding `types.py`) |
| Source-health aggregation, catalogue and rule-route content | Kay | Route content comes from the pack (`decision/public_rules.py`); health aggregation in `integration/health.py` |

Changes to `decision/rules/types.py` or `integration/sources/types.py` need both owners' approval, because they change the contract on both sides.

**Two-person review** is mandatory for:
- any predicate whose result changes a PE input: student UC/CTR gates, exceptions, the council-tax route and its discount fractions;
- any numeric rule value: waits, discounts, age bounds, offer prices;
- prerequisite semantics. The engine treats `prerequisite_ids` as "any one of these, actually awarded or earlier in the plan". Kay confirms this per rule; for example, SCP's qualifying benefits go beyond UC.

**New registry question IDs:** Kay proposes them in a PR to `decision/answers.py`, and Marcus reviews the type, units and bounds as part of Q4. Predicates may name only registry IDs in `Evaluation.missing`.

## Hybrid rule pack

**Data (JSON, hashed):** `data/rules/<pack-version>/` holds everything that is reviewable as data. Each file's hash goes in a rule-pack manifest, which `snapshot_id` combines with the PE manifest:
- entitlement metadata: the `EntitlementRule` fields;
- question specs, in priority order;
- the decision-data `Source` entries, with their internal manifest fields;
- public rule definitions in the OpenAPI `Rule` shape: version, jurisdiction, effective dates, predicate descriptions, explanation template, verification, affected amounts and value base.

The JSON also feeds `GET /v1/entitlements` and `GET /v1/rules/{id}`, so action `rule_ids` resolve.

**Logic (Python, reviewed):** predicates are plain functions, keyed by rule ID and registered in Kay's `decision/rules/` modules. They take a `Household` and return an `Evaluation`. They hold no numbers that belong in the JSON: thresholds, ages and fractions are read from the rule's data.

**Loader (Kay):** the loader binds JSON rules to predicate functions and returns an object implementing `RulePack`, so the orchestration is unchanged. Loading fails, and the pack is not served, on any of these:
- a schema error;
- a rule with no predicate, or a predicate with no rule;
- a prerequisite cycle or an unresolved reference (`prerequisite_ids`, `source_ids`, question IDs);
- a hash mismatch.

An expired or undated rule is loaded but disabled for numbers: it yields `unknown` rather than an amount. Legal expiry wins over cache freshness.

**Acceptance:** Kay's pack is added to `PACKS` in `services/tests/test_rule_pack_contract.py` and must pass unchanged. It must also keep the golden cases in `tests/test_golden_cases.py` passing; where a reviewed rule legitimately changes an outcome, that changes the expected values only after two-person review. It then replaces `SyntheticRulePack` in `decision/app.py`, and the consumer fixtures are regenerated.

## Implementation (B2)

The synthetic stand-in already uses this layout, so the loader is exercised before Kay's pack lands:
- **Data:** `data/rules/synthetic-b2-standin/pack.json`, hashed in `data/rules/manifest.json`.
- **Predicates:** `decision/rules/standin.py`, registered by rule ID.
- **Loader:** `decision/rules/loader.py`.

Each rule declares a `role`, the `RulePack` slot it fills. Each role needs exactly one rule: `uc_student_gate`, `ctr_student_gate`, `student_income`, `council_tax_route`, `scp_child`, `bus_travel` and `broadband_offer`.

**Contract additions** in `decision/rules/types.py`, which need both owners' approval:
- `on(day)` gives a dated view; undated predicate calls raise.
- `catalogue()` and `public_rule(id)` serve the public routes.
- `LiabilityRoute.discounts` carries the route fractions from the pack's data instead of code.

**Tests:**
- `tests/test_rule_loader.py` covers every refusal case and date disabling.
- `tests/test_rule_pack_contract.py` is the conformance suite.

The migration left every PE request and every consumer fixture unchanged.

**Glasgow 2026/27 draft pack.** For time, Marcus added `data/rules/glasgow-2026-27-draft/` (renamed `glasgow-2026-27/` at sign-off) with predicates in `decision/rules/glasgow.py`. It is now the default (`UNCLAIMED_RULE_PACK`). It carries official source URLs (gov.uk, legislation.gov.uk, mygov.scot, Transport Scotland, Ofcom), effective dates for 2026/27 and the real parameters, and it reuses the stand-in's logic. The real adapters arrived at the same time:
- the Scottish Government band charges and Ofcom tariffs as hashed snapshots in `data/sources/`;
- the postcodes.io resolver.

All of this is Kay's area, so it is a draft for his two-person review. Every source stays `unverified_check_before_build`, which keeps assessments degraded until he confirms or replaces it.

## Rationale and alternatives

The hybrid keeps reviewable, dated, hashable facts in data, where the provenance manifest and public rule routes need them. Logic stays in Python, where the student and liability predicates are clearest and directly unit-tested. Alternatives rejected:
- **Predicates as ad hoc Python, like the B2 stand-in:** no hashable data, no source for `/v1/rules`, and numbers hidden in code.
- **A fully declarative JSON predicate language:** needs an interpreter we would have to build and review, and is harder to read than the code it replaces for the six-group slice.

## Consequences

- The synthetic stand-in (`decision/rules/standin.py`) stays until the reviewed pack passes acceptance. It can be migrated to the hybrid layout first, so the loader is exercised early.
- Assessments stay `degraded=true` while any synthetic rule or source is in use.
- Rule-pack changes alter the pack hash. That hash will feed `snapshot_id` once the combined manifest is frozen in B3; until then `snapshot_id` stays null, because the stand-ins are not an immutable reviewed snapshot. If a change alters a PE input plan, it also alters the batched request keys, so the PE fixtures must be re-recorded.

## Update, 17 October 2026

Status corrections only; the decisions above are unchanged.

- **Pack selection:** packs are selected in `decision/wiring.py` (`PACKS`, `UNCLAIMED_RULE_PACK`), not `decision/app.py`, and there is no `SyntheticRulePack` class. The stand-in is the `synthetic-b2-standin` pack. Under **Acceptance**, read "replaces `SyntheticRulePack` in `decision/app.py`" as "becomes the default in `decision/wiring.py`". The Glasgow pack is already that default.

## Update, 18 October 2026

Orchestration interpretation of "disabled for numbers" (Marcus; **needs Kay's confirmation**):

- An unknown from a rule outside its effective dates is not an open question, because no answer resolves it. ADR 0009's high bound resolves unknown household facts for the household; it does not supply a missing legal basis. So an out-of-effect gate suppresses the model's amounts rather than passing them through. The action stays listed with eligibility `unknown` and no lower, base or upper amount, and it adds nothing to the headline in any scenario. An action whose every prerequisite is in that state gets no amount either. If an unvalued action finds no plan slot, it is disclosed in `omitted_entitlement_ids`. An unanswered gate keeps ADR 0009's treatment.
- The pack reports a disabled rule only as `unknown`. Predicates return the same status for unanswered facts, sometimes with no `missing` question IDs (for example, an unknown student status). The orchestration therefore reads the effective dates from the rule's public definition (`RulePack.public_rule`) instead of the loader's reason text. Tests pin that this agrees with the loader for every rule in both packs.
- The loader disables the council-tax route as `LiabilityRoute("none", "none", unknown)`. The orchestration treats any unknown route whose bracket is a single point as undetermined: the route is reported as `unknown`, the residual is null rather than the full bill, and council-tax relief and CTR get no amount. The root cause, a disabled route that reads as "no discount", stays in `decision/rules/loader.py` for Kay; it is a two-person change.
- Exception: if the household has an exemption recorded (`existing_route: exempt`), the residual stays known at zero, because an exempt bill is zero whatever the route rule says. A recorded single person discount does not get this exception, because its fraction comes from the out-of-effect rule's data.
- A plan whose every action is unknown in the high bound has an `unknown` headline, not a confident £0.
- `student_income` is not a gate. The pack exposes it only as `StudentGates.student_income_unmodelled`, which is true whenever the rule does not pass. An expired `student_income` rule therefore leaves the UC and CTR gates in effect and disables nothing. Instead it marks UC and CTR as disputed (ADR 0009: counted in the high bound only) for every household, students or not. This is conservative but broad. Kay may prefer that the loader report it differently.

## Update, 18 October 2026: Glasgow pack signed off

Kay and Marcus signed off every rule in the Glasgow 2026/27 pack (issue #11, [review record](../rule-review-glasgow-2026-27.md)). Each rule carries both dated sign-offs. A rule is `verified` only when no item was left open against it or its sources: three items open at sign-off (#34–#36) keep their sources, four rules and four entitlements unverified, and the placeholder effective dates (#37) were accepted as a known limit. An entitlement follows all of its rules; a source needs at least one verified rule citing it. The pack and manifest label changed from `draft` to `reviewed`.

- Responses that rest on an unverified source stay degraded, which today includes every assessment, because the pack's sources are all in its provenance; those that use the band-charge or offer snapshots in `data/sources/` also wait on issue #12.
- The version ID changed from `glasgow-2026-27-draft` to `glasgow-2026-27`: the data directory, every rule's `version`, the `UNCLAIMED_RULE_PACK` default and the `rule_pack_version` in assessments and consumer fixtures. The manifest hash pins the signed-off content.
- The "Glasgow 2026/27 draft pack" paragraph above describes how the pack arrived; this update supersedes its statement that every source stays unverified.
