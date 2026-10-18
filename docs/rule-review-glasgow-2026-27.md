# Glasgow 2026/27 rule pack: two-person review record

Issue #11. Draft evidence prepared 2026-10-18 against primary sources. **Every rule was signed off by Kay and Marcus on 2026-10-18.** A rule is `verified` only if no item was left open against it or its sources (below): three items (#34–#36) were open at sign-off, so their sources, rules and entitlements stay `unverified_check_before_build`; the placeholder effective dates (#37) were accepted as-is. Kay and Marcus sign off per rule by adding to that rule's `review.sign_offs` in `data/rules/glasgow-2026-27/pack.json` (`{"reviewer": "...", "date": "YYYY-MM-DD"}`), then flipping `verification` on the rule once its sources are verified, then on an entitlement once every rule it uses is verified. A source is verified once checked and cited by at least one verified rule. `tests/test_glasgow_rules.py` fails a rule flip without two distinct dated sign-offs or ahead of its sources, an entitlement flip ahead of its rules, and a source flip with no verified rule citing it.

## Findings from the primary-source check

| Rule | Finding | Change made |
| --- | --- | --- |
| `ctr-student-exclusion` | SSI 2021/249 reg 20(3) also exempts students with a UC award and lone parents; the draft reused the stricter UC gate. | Own predicate passes both cases. |
| `ctr-student-exclusion` | A lone parent is responsible for a child or young person (reg 2); any household member related as `child`, including an adult, was counted. | Lone parent needs a child aged 15 or under (`lone_parent_max_child_age`); 16 to 19 year olds are young persons only in non-advanced education, not asked. |
| `ctr-student-exclusion` | Reg 20(3)(c)-(j) (disability premium, incapacity or limited capability for 196 days, placed children, under-21 courses, disability support) have no question, yet a student who answers no to the child and disability questions is excluded. The disability question is now the stricter UC test, so a student on PIP alone, without limited capability for work, answers no and is excluded from CTR although (c) or (j) may apply. | Resolved (#33): optional question `student-ctr-other-exception` added (Marcus's decision). After Kay's PR #42 review it is a single-choice list, one choice per exception plus "None of these", so a student who meets only one condition can see it on its own rather than answering a compound yes/no. Any listed exception excepts the student (funding then counts as unmodelled), "None of these" excludes, skipped or unanswered leaves CTR unknown and is not asked again. Asked only while CTR is open for a liable, non-exempt student with no UC award, not a lone parent and no child or disability exception; a claimed but not yet awarded CTR is still asked, because its open gate brackets the modelled amount. The Alex persona answers "None of these" (its story is an excluded student). Checked against reg 20(3) as amended: (j) covers student support given on account of deafness only (SSI 2023/38), and (g) a student couple responsible for a child is included. |
| `student-income-unmodelled` | A UC award or lone parenthood passes the CTR gate with no exception question true, so unconfirmed student funding was treated as nil. | Both routes count as excepted. |
| `uc-student-exclusion` | Disability exception needs limited capability for work assessed before the course **and** PIP/DLA/ADP-type award; the question said "or". | Question reworded to both conditions. |
| `council-tax-liability-route` | Zero counted adults was treated as exempt even when disregarded for other reasons. | Exempt only with student evidence; otherwise `unknown` (bounds none..exempt). |
| `council-tax-liability-route` | mygov.scot states no single person discount percentage. The 25% (1/4) is in the Local Government Finance Act 1992 s.79(3) ("the appropriate percentage" means 25 per cent), applied by s.79(1)(a) (only one resident, not disregarded): [legislation.gov.uk](https://www.legislation.gov.uk/ukpga/1992/14/section/79), checked 2026-10-18 against the revised version current to 17 October 2026. No publisher effective date: the rate is in the Act as enacted; s.79(2)(a) was repealed 2005-04-01 (SSI 2005/51) and does not affect it. Disregards are in the Council Tax (Discounts) (Scotland) Consolidation and Amendment Order 2003, SSI 2003/176 (made 2003-03-11, in force 2003-04-01; students art. 6, apprentices art. 5): [legislation.gov.uk](https://www.legislation.gov.uk/ssi/2003/176), checked 2026-10-18, original version only so later amendments are unconfirmed. No 1993 Discounts Order is current (the earlier citation was wrong): the 1992 Order and its 1993 amendment were revoked by the 2003 Order. | **Citation found (#34); still open until the two-person change that resolves it.** Sources `lgfa-1992-section-79` and `council-tax-discounts-order-2003` are added, but nothing is re-signed, so this rule, `mygov-council-tax-discounts` and the council tax relief entitlement stay unverified. `ctr-student-exclusion` cites the same source, so it and the CTR entitlement wait too. |
| `scp-eligible-child` | Under 16 confirmed (age 15 max). Qualifying awards also include income-based JSA, and Pension Credit/Income Support/income-related ESA only if the claimant alone is named; only UC is a core entitlement. | Prerequisite left as UC. **Open at two-person sign-off, 2026-10-18 (#35).** SCP stays understated for households whose qualifying award is not UC; the entitlement now tells users it may be understated, and the rule, source and entitlement stay unverified. |
| `ypfbt-age-range` | 5 to 21 inclusive confirmed. The page does not say whether cover ends on the 22nd birthday. | Source URLs corrected to the `under-22s-free-bus-travel` page. **Open at two-person sign-off, 2026-10-18 (#36).** `max_age` stays 21; birthday semantics unconfirmed, so the rule, source and entitlement stay unverified. |
| `broadband-social-tariff-offer` | Offer prices and eligibility are reviewed under issue #12. | None. |
| all | Effective dates 2026-04-01 to 2027-03-31 are financial-year placeholders, not taken from a publisher. | **Accepted as-is at two-person sign-off, 2026-10-18.** Dates stay financial-year placeholders. Issue #37 adds a per-rule `effective_note` with the publisher check below; nulling is issue #52. |

## Effective dates (issue #37, checked 2026-10-18)

A publisher page edit date is not an effective date. The placeholder dates stay in the pack until issue #52 nulls them; the loader disables a rule with a null date. Each rule's `effective_note` records the same finding.

| Rule | Publisher-stated from / to | Source |
| --- | --- | --- |
| `uc-student-exclusion` | None found. Reg 14 shows amendment versions from 2013-04-29 but no commencement note or end date. | [UC Regs 2013 reg 14](https://www.legislation.gov.uk/uksi/2013/376/regulation/14), [GOV.UK UC eligibility](https://www.gov.uk/universal-credit/eligibility) (no dates) |
| `ctr-student-exclusion` | From 2022-04-01 ("in force at 1.4.2022"); no end date. Amended 2022-03-31 and 2023-04-01. | [SSI 2021/249 reg 20](https://www.legislation.gov.uk/ssi/2021/249/regulation/20) |
| `student-income-unmodelled` | None; depends on SAAS funding rules, unverified. | [SAAS key facts](https://www.saas.gov.uk/files/447/saas-student-funding-key-facts.pdf) |
| `council-tax-liability-route` | None; page last updated 2026-04-01 only. | [mygov.scot council tax](https://www.mygov.scot/council-tax/discounts-exemptions-and-reductions) |
| `scp-eligible-child` | None; page last updated 2022-11-14 only. | [mygov.scot SCP](https://www.mygov.scot/scottish-child-payment) |
| `ypfbt-age-range` | None; no last-updated date. | [Transport Scotland](https://transport.gov.scot/concessionary-travel/under-22s-free-bus-travel) |
| `broadband-social-tariff-offer` | None; page last updated 2026-10-02 only. | [Ofcom social tariffs](https://www.ofcom.org.uk/phones-and-broadband/saving-money/social-tariffs) |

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

Verified after sign-off: `uc-student-exclusion`, `student-income-unmodelled` and `broadband-social-tariff-offer`; the Universal Credit and broadband social tariff entitlements; and the sources `gov-uk-uc-students`, `uc-regulations-2013-reg-14`, `ctr-scotland-regulations-2021` and `ofcom-social-tariffs-guidance`. Every source was re-checked on 2026-10-18 (`last_checked_at`). The other four rules, four entitlements and three sources stay unverified until #34, #35 or #36 is resolved; that needs no new sign-off of the unchanged rule, only its `verification` flip in a reviewed PR.

Kay and Marcus agreed, cross-referenced and signed off every rule verbally on 2026-10-18; Marcus recorded both sign-offs in the pack, and Kay confirms his in writing on the pull request that records them. Four items were open at that sign-off: the 25% single person discount, whose cited Discounts Order 1993 was wrong and is now replaced by LGFA 1992 s.79 and SSI 2003/176 (#34), SCP's non-UC qualifying awards (#35), the free bus travel 22nd-birthday semantics (#36), and the placeholder effective dates (#37). All four issues stay open. Kay's review of PR #42 objected to marking rules with known gaps as verified, so the first three hold their rules unverified (responses that use them stay degraded) rather than being accepted as-is; #37 touches every rule and is accepted as a known limit. Resolving any of them is a new two-person change. The broadband rule's offer prices and the decision-data snapshots in `data/sources/` are reviewed separately under issue #12 and stay `unverified_check_before_build`, so assessments that use them stay degraded.

## After sign-off

The pack and manifest label is `reviewed`, and the version ID is `glasgow-2026-27` (it was `glasgow-2026-27-draft` until this sign-off). The ID names the data directory, every rule's `version`, the `UNCLAIMED_RULE_PACK` value and the `rule_pack_version` in every assessment and consumer fixture, all renamed together. The manifest's `sha256` pins the signed-off content: any later edit changes the hash, and a change to a rule needs a new two-person review.

## Proposed registry question IDs (for a separate `decision/answers.py` PR)

`student-ctr-other-exception` (reg 20(3)(c)-(j)) is now in the registry and the pack. Issue #38 registers three booleans for Marcus to review under Q4: `student-limited-capability-before-course` (splits the UC disability test), `scp-income-based-jsa-held` (you or your partner get income-based JSA) and `scp-claimant-sole-named-benefit` (you alone are named on Pension Credit, Income Support or income-related ESA). No rule asks them yet; they back the #35 pack questions. `student-lone-parent` is not added because the household facts derive it, and `scp-qualifying-benefit-held` was dropped as ambiguous about the sole-named condition.

## Jamie residual CTR: independent comparison (issue #39)

**Status: manual comparison reported by Kay; evidence incomplete; adviser review pending.** Manual comparison with the Glasgow council tax reduction calculator performed by Kay (naykakashima), 2026-10-18, reported as consistent with PolicyEngine's £0 residual CTR for Jamie. Calculator inputs and the exact figure were not recorded. This entry records Kay's report only; it has not been checked against the calculator by anyone else, and without the inputs and figure it cannot be reproduced. Pedro's money-adviser review is still pending. Glasgow City Council pages block automated access: the calculator run is manual and must not be scripted or bypassed.

### Input sheet for Kay (synthetic Jamie, 2026-27)

Sources: `data/policyengine/fixtures/jamie-2026.json`, `services/decision/profiles.py` (`jamie-band-b-2026-27`), `data/sources/source-provenance.json`.

| Input | Value | Note |
| --- | --- | --- |
| Council area | Glasgow City | |
| Period | 2026-27 (2026-04-01 to 2027-03-31) | Use the calculator's 2026-27 scheme if offered; record the year it applies |
| Household | Jamie (24, applicant) and one child (3), single parent | Not a student; no partner |
| Earnings | £14,000 a year, about 20h/week | Employment income, gross. Record how the calculator asks for it (weekly or monthly, net or gross) and the conversion used |
| Rent | £7,200 a year | £600 a month; rent is not an input to CTR itself, enter only if asked |
| Council tax band | B | |
| Band B annual charge | £1,326.89 (council tax only, excludes water and sewerage) | Band D £1,706.00 x 280/360, Scottish Government workbook, checked 2026-10-18. The PE fixture used an illustrative £1,400, so compare against the official figure and note the difference |
| Universal Credit | Claiming (PE estimate about £10,241 a year) | Rounded model estimate, not an entitlement. Enter only if the calculator asks for benefits received |
| Child Benefit | Claiming (about £1,407 a year) | As above |
| Scottish Child Payment | Claiming (about £1,466 a year) | As above |
| Savings, other income, other adults | None assumed | Record every default the calculator applies |

### Results template

| Field | Entry |
| --- | --- |
| Calculator URL and scheme year | not recorded |
| Date run | 2026-10-18 (per Kay's report) |
| Reviewer | Kay (naykakashima) |
| Inputs as entered, including defaults | not recorded |
| Calculator result (CTR per week and per year) | not recorded |
| PolicyEngine result being compared | £0 a year (`jamie-2026.json`, 2.135.3, £1,400 illustrative bill) |
| Matches PE? | Reported consistent with £0 by Kay; exact figure not recorded |
| Adviser review (Pedro): requested on / outcome | pending / pending |

### Outcome rules

- Never claim validation beyond what is recorded here: Kay's report, with no inputs or figure. Re-run and record the inputs and figure if CTR is to rest on this check. Leave the adviser review as pending until Pedro responds.
- On a mismatch, raise an issue with Marcus. Draft: *"Jamie residual CTR differs from the Glasgow calculator: PE £0 a year vs calculator £X. Inputs: [as entered]. Date and reviewer: [..]. Suspect: [income disregards, child element, UC treatment, bill basis]. Blocks enabling CTR; affects #11 and #14."*
- Update #11 and #14 with the outcome either way.
