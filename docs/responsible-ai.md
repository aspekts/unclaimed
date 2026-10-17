# Responsible AI

## Where was AI used?

AI assisted drafting this repository's specifications; people must review policy facts and implementation choices. **No AI is required for the six-group core path. Document upload is a stretch goal.** Planned optional product use: extract structured facts from letters/payslips and rewrite deterministic traces in plain English. Neither feature exists here. No production AI provider has been selected.

## Which decisions stay human?

The user confirms every extracted fact, chooses whether to send a document and decides whether to apply. Teammates own rule interpretation, source approval, likelihood/effort assumptions, accessibility and release sign-off. Eligibility, amounts, ranking and unlocks are deterministic; no LLM determines entitlement or submits a claim.

## How is output checked?

Schema/type validation precedes fact confirmation. Treat uploaded text as untrusted data; ignore embedded instructions and forbid tool execution or retrieval from document instructions. A claim verifier compares every amount, scheme, condition and source identifier in generated explanations against structured engine output; reject additions and contradictions, then use a template. Never accept an explanation merely because its numbers match. Test hallucinated conditions, swapped people, prompt injection and omitted caveats. Human review is mandatory for rule packs.

## What if AI is unavailable or wrong?

Manual entry and templated explanations are the complete default path. Extraction timeouts, invalid schemas, uncertain OCR or verifier failures never block assessment and never silently populate confirmed facts. Tell the user to correct or discard extraction. Optional extraction moves to a later phase; raw uploads are not part of the initial API contract.

## Privacy, equity and accountability

No names, NI numbers, bank details or exact addresses are needed. Use postcode only for council resolution, then discard it; manual council selection is available. No accounts, analytics containing household facts, request-body logs or persistent profile cache. Clear form state on reset; return Cache-Control: no-store. Hosted fallback and any future external AI processing require explicit informed consent and a reviewed retention policy. Uploaded originals must be deleted after transient processing; provider retention, consent wording and UK GDPR assessment are **Unverified — check before build** and block upload launch.

Compare outcomes across students, lone parents, carers, disabled users and unknown immigration/residency statuses. Do not infer sensitive characteristics. Where rules are incomplete, label uncertainty and link official advice. Qualitative likelihood labels are not calibrated probabilities; never map them to arbitrary ranking weights. Explain source age, disputed model outputs and missing coverage without claiming official approval.

## Estimates, liability and financial information

Every result/headline/copied plan says: “Estimate only — not an eligibility determination. Confirm with the awarding body before claiming.” Explain ongoing duties, overpayment debt and wrongly claimed discount risks. Refer complex or conflicting cases to [Citizens Advice Scotland](https://www.cas.org.uk/) or [UofG Money Advice](https://www.gla.ac.uk/myglasgow/registry/finance/funds/financial%20advice/).

LISA and Help to Save are information, not advice, excluded from ranked actions and the headline. Show required contributions, lock-in/access, bonus timing, the LISA 25% withdrawal charge and planned replacement uncertainty. No product endorsement or “free money” framing. See the [dated source register](data-sources.md).
