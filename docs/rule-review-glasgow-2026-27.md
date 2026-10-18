# Glasgow 2026/27 rule pack: two-person review record

Issue #11. Draft evidence prepared 2026-10-18 against primary sources. **Every rule was signed off by Kay and Marcus on 2026-10-18 and is verified**, as are the pack's entitlements and sources; open items were accepted as-is (below), not resolved. The pack keeps its `glasgow-2026-27-draft` ID so existing references resolve (see [After sign-off](#after-sign-off)). Kay and Marcus sign off per rule by adding to that rule's `review.sign_offs` in `data/rules/glasgow-2026-27-draft/pack.json` (`{"reviewer": "...", "date": "YYYY-MM-DD"}`), then flipping `verification` on the rule, then on an entitlement or source once every rule using it is verified. `tests/test_glasgow_rules.py` fails a rule flip without two distinct dated sign-offs, and an entitlement or source flip ahead of its rules.

## Findings from the primary-source check

| Rule | Finding | Change made |
| --- | --- | --- |
| `ctr-student-exclusion` | SSI 2021/249 reg 20(3) also exempts students with a UC award and lone parents; the draft reused the stricter UC gate. | Own predicate passes both cases. |
| `ctr-student-exclusion` | A lone parent is responsible for a child or young person (reg 2); any household member related as `child`, including an adult, was counted. | Lone parent needs a child aged 15 or under (`lone_parent_max_child_age`); 16 to 19 year olds are young persons only in non-advanced education, not asked. |
| `ctr-student-exclusion` | Reg 20(3)(c)-(j) (disability premium, incapacity or limited capability for 196 days, placed children, under-21 courses, disability support) have no question, yet a student who answers no to the child and disability questions is excluded. The disability question is now the stricter UC test, so a student on PIP alone, without limited capability for work, answers no and is excluded from CTR although (c) or (j) may apply. | Resolved (#33): optional question `student-ctr-other-exception` added (Marcus's decision). After Kay's PR #42 review it is a single-choice list, one choice per exception plus "None of these", so a student who meets only one condition can see it on its own rather than answering a compound yes/no. Any listed exception excepts the student (funding then counts as unmodelled), "None of these" excludes, skipped or unanswered leaves CTR unknown and is not asked again. Asked only while CTR is open for a liable, non-exempt student with no UC award, not a lone parent and no child or disability exception; a claimed but not yet awarded CTR is still asked, because its open gate brackets the modelled amount. The Alex persona answers "None of these" (its story is an excluded student). Checked against reg 20(3) as amended: (j) covers student support given on account of deafness only (SSI 2023/38), and (g) a student couple responsible for a child is included. |
| `student-income-unmodelled` | A UC award or lone parenthood passes the CTR gate with no exception question true, so unconfirmed student funding was treated as nil. | Both routes count as excepted. |
| `uc-student-exclusion` | Disability exception needs limited capability for work assessed before the course **and** PIP/DLA/ADP-type award; the question said "or". | Question reworded to both conditions. |
| `council-tax-liability-route` | Zero counted adults was treated as exempt even when disregarded for other reasons. | Exempt only with student evidence; otherwise `unknown` (bounds none..exempt). |
| `council-tax-liability-route` | mygov.scot states no single person discount percentage. 25% (1/4) rests on the Discounts Order 1993. | **Accepted as-is at two-person sign-off, 2026-10-18.** Not confirmed on legislation.gov.uk. |
| `scp-eligible-child` | Under 16 confirmed (age 15 max). Qualifying awards also include income-based JSA, and Pension Credit/Income Support/income-related ESA only if the claimant alone is named; only UC is a core entitlement. | Prerequisite left as UC. **Accepted as-is at two-person sign-off, 2026-10-18.** SCP stays understated for households whose qualifying award is not UC. |
| `ypfbt-age-range` | 5 to 21 inclusive confirmed. The page does not say whether cover ends on the 22nd birthday. | Source URLs corrected to the `under-22s-free-bus-travel` page. **Accepted as-is at two-person sign-off, 2026-10-18.** `max_age` stays 21; birthday semantics unconfirmed. |
| `broadband-social-tariff-offer` | Offer prices and eligibility are reviewed under issue #12. | None. |
| all | Effective dates 2026-04-01 to 2027-03-31 are financial-year placeholders, not taken from a publisher. | **Accepted as-is at two-person sign-off, 2026-10-18.** Dates stay financial-year placeholders. |

## Sign-off

| Rule | Kay (`naykakashima`) | Marcus (`aspekts`) |
| --- | --- | --- |
| `uc-student-exclusion` | 2026-10-18 | 2026-10-18 |
| `ctr-student-exclusion` | 2026-10-18 | 2026-10-18 |
| `student-income-unmodelled` | 2026-10-18 | 2026-10-18 |
| `council-tax-liability-route` | 2026-10-18 | 2026-10-18 |
| `scp-eligible-child` | 2026-10-18 | 2026-10-18 |
| `ypfbt-age-range` | 2026-10-18 | 2026-10-18 |
| `broadband-social-tariff-offer` | 2026-10-18 | 2026-10-18 |

Kay and Marcus agreed, cross-referenced and signed off every rule verbally on 2026-10-18; Marcus recorded both sign-offs in the pack, and Kay confirms his in writing on the pull request that records them. The open items accepted as-is at that sign-off are the four marked above: the 25% single person discount resting on the Discounts Order 1993, SCP's non-UC qualifying awards, the free bus travel 22nd-birthday semantics, and the placeholder effective dates (follow-up issues #34, #35, #36 and #37, which stay open). They are known limits of the verified pack, not resolutions; resolving one is a new two-person change. Kay's split of #11 planned the sign-offs after those issues; this sign-off accepts them as they stand instead. The broadband rule's offer prices and the decision-data snapshots in `data/sources/` are reviewed separately under issue #12 and stay `unverified_check_before_build`, so assessments that use them stay degraded.

## After sign-off

Every rule, entitlement and source in the pack is `verified`, and the pack and manifest label is `reviewed`. The version ID keeps its `-draft` suffix: it is the data directory, every rule's `version`, the `UNCLAIMED_RULE_PACK` value and the `rule_pack_version` in every assessment and consumer fixture, so renaming it is a separate change.

## Proposed registry question IDs (for a separate `decision/answers.py` PR)

`student-ctr-other-exception` (reg 20(3)(c)-(j)) is now in the registry and the pack. Remaining candidates, each a boolean for Marcus to review under Q4: `student-limited-capability-before-course` (splits the UC disability test), `scp-claimant-sole-named-benefit` (Pension Credit, Income Support, income-related ESA), and `student-lone-parent` only if the household facts cannot derive it.
