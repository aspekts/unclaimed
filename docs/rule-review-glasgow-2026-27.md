# Glasgow 2026/27 draft rule pack: two-person review record

Issue #11. Draft evidence prepared 2026-10-18 against primary sources. **No rule is verified.** Kay and Marcus sign off per rule by adding to that rule's `review.sign_offs` in `data/rules/glasgow-2026-27-draft/pack.json` (`{"reviewer": "...", "date": "YYYY-MM-DD"}`), then flipping `verification` on the rule, its entitlement and its sources. `tests/test_glasgow_rules.py` fails a flip without two distinct dated sign-offs.

## Findings from the primary-source check

| Rule | Finding | Change made |
| --- | --- | --- |
| `ctr-student-exclusion` | SSI 2021/249 reg 20(3) also exempts students with a UC award and lone parents; the draft reused the stricter UC gate. | Own predicate passes both cases. |
| `uc-student-exclusion` | Disability exception needs limited capability for work assessed before the course **and** PIP/DLA/ADP-type award; the question said "or". | Question reworded to both conditions. |
| `council-tax-liability-route` | Zero counted adults was treated as exempt even when disregarded for other reasons. | Exempt only with student evidence; otherwise `unknown` (bounds none..exempt). |
| `council-tax-liability-route` | mygov.scot states no single person discount percentage. The 25% (1/4) is in the Local Government Finance Act 1992 s.79(3) ("the appropriate percentage" means 25 per cent), applied by s.79(1)(a) (only one resident, not disregarded): [legislation.gov.uk](https://www.legislation.gov.uk/ukpga/1992/14/section/79), checked 2026-10-18 against the revised version current to 17 October 2026. Not an effective-date change: the rate is in the Act as enacted; s.79(2)(a) was repealed 2005-04-01 (SSI 2005/51) and does not affect it. The Discounts Order 1993 governs who is disregarded, not the rate. | Source `lgfa-1992-section-79` added to the pack and rule; docstring corrected. **Closed (#34); the Order 1993 disregard list is not independently re-checked.** |
| `scp-eligible-child` | Under 16 confirmed (age 15 max). Qualifying awards also include income-based JSA, and Pension Credit/Income Support/income-related ESA only if the claimant alone is named; only UC is a core entitlement. | Prerequisite left as UC; **open: confirm with Marcus that missing alternatives are acceptable** (understates SCP for non-UC households). |
| `ypfbt-age-range` | 5 to 21 inclusive confirmed. The page does not say whether cover ends on the 22nd birthday. | Source URLs corrected to the `under-22s-free-bus-travel` page. **Open: birthday semantics.** |
| `broadband-social-tariff-offer` | Offer prices and eligibility are reviewed under issue #12. | None. |
| all | Effective dates 2026-04-01 to 2027-03-31 are financial-year placeholders, not taken from a publisher. | **Open: confirm per rule.** |

## Sign-off

| Rule | Kay | Marcus |
| --- | --- | --- |
| `uc-student-exclusion` | pending | pending |
| `ctr-student-exclusion` | pending | pending |
| `student-income-unmodelled` | pending | pending |
| `council-tax-liability-route` | pending | pending |
| `scp-eligible-child` | pending | pending |
| `ypfbt-age-range` | pending | pending |
| `broadband-social-tariff-offer` | pending | pending |

## Proposed registry question IDs (for a separate `decision/answers.py` PR)

None added here. Candidates, each a boolean for Marcus to review under Q4: `student-limited-capability-before-course` (splits the UC disability test), `scp-claimant-sole-named-benefit` (Pension Credit, Income Support, income-related ESA), and `student-lone-parent` only if the household facts cannot derive it.
