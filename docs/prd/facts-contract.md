# Shared minimum-facts contract

17 October 2026 · Q5 design baseline selected by the working agent under Marcus's instruction. Applies to frontend intake, API validation, decision rules, PE mapping and fixtures. Marcus owns the wire contract; Kay reviews source/rule meanings; Abdu and Sophina consume the same fields.

Adopted in OpenAPI 0.3.0 as optional fields with runtime cross-field validation ([ADR 0009](../adr/0009-b2-orchestration-decisions.md)); this brief remains the semantic reference for those fields. Existing request examples remain valid. Marcus separately owns Q4's question-type schema extension and validation. Do not create competing question IDs or frontend-only substitutes for these facts.

## Common semantics

- Keep existing `facts.people`, `council`, `rent_annual_pence`, `capital_pence` and `council_tax_annual_pence`. The latter is the gross council-tax-only baseline before relief, excluding water/sewerage.
- Money is non-negative integer GBP pence, bounded at 100,000,000 per monetary field. A name containing `annual` means an annual rate, not last year's receipts; a name containing `monthly` means a monthly rate. Conversion to the next 12 months must state its assumptions and respect known dates. An annual rate is not a promise of a full year's payment.
- Optional fields may be omitted. Omission and explicitly permitted null mean unknown; zero and false are confirmed answers. Unknown amounts must never become zero.
- Dates are ISO calendar dates. Person IDs reference `facts.people[].id`. Offer/provider IDs reference reviewed catalogues. Reject unknown keys, duplicate scoped entries, invalid references and contradictory confirmed facts with 422.
- Ask only for facts needed by a candidate action. Missing details block the affected conclusion or amount, rather than the whole independent assessment. Do not infer legal eligibility from these input states.

## Benefit-specific awards

Add optional `facts.benefit_awards[]`, maximum 50 entries. Each entry has required `entitlement_id` and `status`; optional `person_id`, `current_annual_pence`, `effective_from` and `effective_to`.

- `entitlement_id`: allowlisted catalogue ID. Initial supported award records are `universal-credit`, `scottish-child-payment`, `council-tax-reduction` and diagnostic `child-benefit`. A reviewed broadband offer may require another benefit; add its supported record before enabling that qualification path.
- `status`: `awarded`, `pending`, `not_awarded` or `unknown`. Applying is `pending`; it never satisfies an awarded-benefit prerequisite. `not_awarded` covers confirmed absence of an award, without inventing a reason.
- `person_id`: required for Scottish Child Payment, identifying the child; omitted for household/benefit-unit records in this initial single-benefit-unit API. Other entitlement scopes must be declared before expansion.
- `current_annual_pence`: nullable annualised amount already awarded at the assessment date. Missing amount on an awarded record stays unknown. Do not subtract it from an estimate for a different person, scope or period. Existing awards remain in the baseline and may affect another claim's incremental value.
- `effective_from/to`: nullable known award dates; do not require an invented end date for an ongoing award. Known dates must be ordered. Unknown timing prevents a confident timing-dependent amount.
- Uniqueness is `(entitlement_id, person_id-or-household)`. Positive current amounts require `status=awarded`; other statuses permit only omitted/null amounts or confirmed zero.

Keep `already_claimed_ids` for current-contract compatibility. It prevents recommending the same new claim twice but does not prove award status or amount. When both representations are supplied, reconcile them; a claimed ID paired with an explicitly `not_awarded` record is contradictory and returns 422. A pending application may be claimed without being awarded. Missing amounts withhold the affected incremental estimate; do not recommend a duplicate application.

Retain the existing `qualifying-benefit-awarded` / `qualifying-benefit-id` question IDs only as legacy design inputs. New intake uses the scoped records above; do not implement two independent sources of award truth. A future mapping must reject conflicting supplied representations.

## Council-tax liability and existing relief

Add optional `facts.council_tax` with these optional, nullable fields:

- `liable`: boolean; whether the household has a council-tax liability for the relevant period.
- `liability_from`, `liability_to`: ordered liability dates, when known.
- `existing_route`: `none`, `single_person_discount`, `exempt` or `unknown`; mutually exclusive, matching the response's route names.
- `current_ctr_annual_pence`: council-tax reduction already applied to the bill; not a second cash benefit. If also supplied as an award amount, the values must agree.
- `current_bill_annual_pence`: council-tax-only amount currently payable after existing relief, excluding water/sewerage.

Use the existing typed student/disregarded-adult facts to evaluate a proposed route. Do not infer exemption solely from a student's presence. Establish exemption or SPD first, then calculate CTR on residual liability. Account for existing relief exactly once; zero payable bill is not proof of a particular relief route. Do not reconstruct a gross baseline from a net bill when the applied relief is unknown. Dates and rates must cover the valuation period before a full-year saving can be stated.

## Broadband

Add optional `facts.broadband` with optional nullable `provider_id`, `current_monthly_pence`, `exit_cost_pence`, `offer_id`, `service_available` and `offer_available`.

- `provider_id` and `offer_id` are reviewed catalogue IDs. Current provider is not assumed to be the selected offer's provider.
- `service_available` and `offer_available` are booleans: availability of the relevant service at the household and confirmation that the selected offer is available. No household address is added to the contract.
- `current_monthly_pence` is displaced current spend; `exit_cost_pence` is the known one-off cost. Unknown costs stay unknown. New offer prices, qualifying awards and terms come from reviewed source data, never a client-supplied price.
- A pending qualifying claim creates a conditional path. Unknown availability, current spend or exit costs prevents a firm saving. Compute net displaced bill spend once, over supported timing; never substitute an advertised discount.

The existing broadband typed answer IDs describe the same meanings. New intake should use this object after OpenAPI adoption; avoid duplicate controls and reject contradictory legacy answers.

## Bus travel

Add optional `facts.bus_travel[]`, maximum 10 entries, unique by required `person_id`. Optional nullable fields are `card_status` (`active`, `pending`, `expired`, `none`, `unknown`) and `eligible_spend_annual_pence`.

Use each person's age and reviewed residency/qualification rules. An active usable card is already held and creates no new card-application action or duplicate saving. Pending is not active. An absent spend amount allows an unquantified action/signpost, not an invented saving. The existing household-level bus spend question must not be silently assigned to an arbitrary person.

## Team handoff and implementation sequence

1. Use this document for field names, scopes, units and unknown handling. Kay supplies reviewed predicates/catalogue meanings; frontend mocks use these semantics.
2. Marcus's Q4 change defines date/string-ID questions. Add the Q5 objects to OpenAPI before dependent runtime or UI work; keep all additions optional and explicitly typed.
3. Add schema-valid synthetic awarded, pending, unknown, partial-award, already-discounted-bill and already-held-card fixtures. Exercise duplicate/conflicting facts and missing-versus-zero validation.
4. Map validated facts to the adapter and rules. Preserve the existing public evidence/reconciliation fields; no new evaluated-predicate trace API is required for the hackathon.

This baseline does not assert complete student exceptions, reviewed offer availability or current Glasgow policy. Those remain source/rule verification work. Unsupported facts and unknowns cannot certify an award.
