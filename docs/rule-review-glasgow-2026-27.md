# Glasgow 2026/27 draft rule pack: two-person review record

Issue #11. Draft evidence prepared 2026-10-18 against primary sources. **No rule is verified.** Kay and Marcus sign off per rule by adding to that rule's `review.sign_offs` in `data/rules/glasgow-2026-27-draft/pack.json` (`{"reviewer": "...", "date": "YYYY-MM-DD"}`), then flipping `verification` on the rule, then on an entitlement or source once every rule using it is verified. `tests/test_glasgow_rules.py` fails a rule flip without two distinct dated sign-offs, and an entitlement or source flip ahead of its rules.

## Findings from the primary-source check

| Rule | Finding | Change made |
| --- | --- | --- |
| `ctr-student-exclusion` | SSI 2021/249 reg 20(3) also exempts students with a UC award and lone parents; the draft reused the stricter UC gate. | Own predicate passes both cases. |
| `ctr-student-exclusion` | A lone parent is responsible for a child or young person (reg 2); any household member related as `child`, including an adult, was counted. | Lone parent needs a child aged 15 or under (`lone_parent_max_child_age`); 16 to 19 year olds are young persons only in non-advanced education, not asked. |
| `ctr-student-exclusion` | Reg 20(3)(c)-(j) (disability premium, incapacity or limited capability for 196 days, placed children, under-21 courses, disability support) had no question, so a student on PIP alone, without limited capability for work, answered no to the disability question and was excluded from CTR. | Issue #33: new boolean question `student-ctr-other-exception` feeds the CTR gate and the student-income rule. Unanswered is `unknown`, never exclusion. The Alex profile answers it no, so Alex's outcome is unchanged. **Marcus to confirm the question route over treating unmodelled exceptions as `unknown`.** |
| `student-income-unmodelled` | A UC award or lone parenthood passes the CTR gate with no exception question true, so unconfirmed student funding was treated as nil. | Both routes count as excepted. |
| `uc-student-exclusion` | Disability exception needs limited capability for work assessed before the course **and** PIP/DLA/ADP-type award; the question said "or". | Question reworded to both conditions. |
| `council-tax-liability-route` | Zero counted adults was treated as exempt even when disregarded for other reasons. | Exempt only with student evidence; otherwise `unknown` (bounds none..exempt). |
| `council-tax-liability-route` | mygov.scot states no single person discount percentage. 25% (1/4) rests on the Discounts Order 1993. | **Open: confirm on legislation.gov.uk.** |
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

`student-ctr-other-exception` (reg 20(3)(c)-(j)) is added by issue #33. Issue #38 registers `student-limited-capability-before-course` (splits the UC disability test) and `scp-claimant-sole-named-benefit` (Pension Credit, Income Support, income-related ESA) as booleans for Marcus to review under Q4; no rule asks them yet, pending the #35 decision. `student-lone-parent` stays unregistered unless the household facts cannot derive it.
