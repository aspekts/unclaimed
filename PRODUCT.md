# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Frontend: Next.js (App Router) with CSS Modules in `apps/web`, a hand-written typed client and no UI or form libraries. The backend is Python ([ADR 0008](docs/adr/0008-python-backend.md)); the only integration surface is the OpenAPI contract in `api/openapi.yaml`.

## Users

- **Jamie, 24, a single parent in Glasgow working about 20 hours a week** (primary). Jamie wants a short answer to one question: *“Which three should I claim first?”* They may be on a phone, short of time, and wary of forms that feel like a test.
- **Alex, 20, a full-time University of Glasgow student** is a labelled “same engine, different answer” second run, never the lead. Alex may end up with fewer than three useful actions.
- Secondary audience: the BlackRock / GUTS judging panel watching the demo.

## Product Purpose

Unclaimed is an estimate-only entitlement action planner. Its promise is “one app, every source, one clear decision”. It compares incremental support across six core groups:
- Universal Credit
- Scottish Child Payment
- Council Tax Reduction
- council-tax exemption / single-person discount
- broadband social tariff
- Young Persons’ Free Bus Travel

It returns up to three ordered, evidenced actions with their value range, prerequisites, effort, waiting time and ongoing duties. It then hands off to official application links. Success target (proposed, not measured): four of five Jamie-like proxy users identify their next actions and one condition within three minutes.

## Positioning

Unclaimed enumerates feasible *combinations* and recalculates interactions before ranking. The top three is therefore dependency-aware and never double-counts a bill reduction. Every ranked action carries a dated rule trace back to its source. A provider failure degrades to a labelled partial result rather than a guess.

## Operating Context

Journey: coverage intro → intake (council, household, home and money, existing support) → follow-up questions → check answers → plan → “why this?” evidence → source status → official application or reset.
- **Coverage:** Glasgow City first. Outside Glasgow, show only supported coverage and explicit gaps.
- **Inputs:** all transient. No accounts, uploads, analytics dimensions or persistent profile.
- **Postcode:** discarded after jurisdiction resolution.
- **Hosted calculation:** needs explicit consent.

## Capabilities and Constraints

- **Demo presentation:** use a concise estimate footnote: “Demo estimates. Final awards are confirmed by the relevant provider.” Keep sample labels and actual failures visible; verification detail belongs in evidence disclosures and Sources. The API retains its canonical estimate notice.
- **Values:**
  - Money is GBP shown as ranges.
  - Missing is unknown, never zero.
  - Null means “Not enough verified information to estimate”.
- **Status vocabulary needs plain-text explanations:** `model_estimate`, `curated_official_rule`, `stale`, `synthetic`, `conflict`.
- **No claim submission or guaranteed awards.**
- **No product endorsement:** LISA and Help to Save are unranked information, kept outside the headline.
- **Referral routes for complex cases:** Citizens Advice Scotland and UofG Money Advice.

## Brand Commitments

- **Name and positioning line:** Unclaimed, with the line “Money left on the table.”
- **Voice:** calm, direct British English. Say “You may be eligible” and “Check the conditions”. Never say “You’ve been awarded”. Never use shame about unclaimed support, alarmist red debt messaging or “free money” framing.
- **No implied endorsement:** do not suggest that Glasgow City Council, BlackRock, GUTS or any awarding body endorses the product. Do not copy their brand assets.
- **Prototype layout is fixed:** the placement and arrangement of elements in `docs/Unclaimed prototype.html` are binding. **Exception (18 October 2026, landing scope only):** at Marcus's request the landing page (`/`) is released from the prototype layout so that it can explain trade-offs and use the mascot as a guide (see `DESIGN.md` › Landing). It still uses the design-system tokens and components. Intake, plan, evidence and status layouts stay bound to the prototype.
- **Standing visual preference:** the category standard, executed at the craft level of Stripe / Linear and Monzo / Starling. This was chosen on 17 October 2026 over more expressive directions. Visual tokens live in `DESIGN.md`.

## Evidence on Hand

- **Personas:** `docs/personas.md`.
- **National figure:** Policy in Practice *Missing Out 2025* (£24.1bn/year unclaimed across Great Britain, 2025/26), attributed and national only.
- **Prototype screens:** `docs/Unclaimed prototype.html`. All amounts in it are synthetic.
- **Absent:** no user-testing results, testimonials, customers or sponsor approval exist. None may be implied.

## Product Principles

1. **One decision, not a catalogue.** Every screen moves Jamie toward “which three, in what order”.
2. **Show the working.** Every number traces to a dated source and a stated assumption.
3. **Unknown is honest.** Gaps, staleness and provider failures are shown plainly, never filled.
4. **Calm over urgency.** No countdowns, auto-advance or pressure. Support is a right, not a windfall.

## Accessibility & Inclusion

WCAG 2.2 AA:
- **Contrast:** normal text ≥4.5:1; large text, controls and focus indicators ≥3:1.
- **Colour:** never the only carrier of status or meaning.
- **Reflow and zoom:** works at 320 CSS px and at 200% zoom.
- **Operation:** keyboard-only, with visible focus.
- **Motion:** honours reduced-motion preferences.
- **Targets:** at least 24×24 px; aim for 44×44 on primary controls.
