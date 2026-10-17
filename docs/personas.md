# Personas and one decision

Synthetic design personas, not eligibility determinations. **Jamie is the one named primary user.** Pedro (`PedroMarkFernandes`) owns Jamie and the student personas, runs user testing and signs off each backend/frontend milestone's persona check; see the [PM track](prd/README.md#milestone-level-pm-track).

| Role / persona | Starting facts | Need and success |
| --- | --- | --- |
| Primary: Jamie, 24, single parent | Glasgow; about 20h/week; £14,000 annual earnings; child aged 3; £7,200 rent; £1,400 illustrative council-tax bill, band B | Decide “Which three should I claim first?”; understand incremental first-year value, claim duties and conditional prerequisites |
| Second run: Alex, 20, full-time UofG student | Glasgow all-student flat; £6,000 earnings; £5,400 rent in the supplied model regression; funding, travel and existing claims to ask | **Same engine, different answer**; establish exemption and exclusions, check free bus travel; accept fewer than three evidenced actions |

Jamie's story: As a working single parent in Glasgow, I want three evidenced next actions for this week so I can prioritise support without repeating every calculator. Jamie could be a **part-time student single parent** to merge the stories: student parents can claim UC subject to other rules and student-income assessment. This is an optional variant, not a new lead.

Never hard-code winners. Jamie may already receive an award; only new value counts. Alex's all-student flat is exempt from council tax (application/evidence may be needed), so SPD and CTR cannot add savings to that same bill. A student lone parent is a separate exception regression: UC/CTR eligibility gates may be allowed while any exemption still limits liability. Scottish free prescriptions, under-26 NHS dental treatment and eye exams are not new savings.

Use the [six-group core scope](PRD.md#3-six-core-entitlement-groups), [decision model](decision-engine.md) and [source register](data-sources.md) for both runs. Offer unknown answers and manual council selection. Complex circumstances go to Citizens Advice Scotland or UofG Money Advice; an estimate is never an award.
