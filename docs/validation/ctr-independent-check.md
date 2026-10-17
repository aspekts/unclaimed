# Independent CTR validation check

17 October 2026. Agreed by Marcus as the hackathon substitute for an independent Glasgow calculator or adviser comparison (backend PRD, "Mandatory PE/correctness cases").

## Method

**The validator:**
- A separate agent (Codex, GPT-6.1-Sol, high reasoning) ran in a scratch thread with no repository, no code and no outputs from this project.
- It received only plain household facts.
- It computed UC, SCP and Scottish CTR from primary sources, including the CTR (Scotland) Regulations 2021 (SSI 2021/249) with the 2026 amendment (SSI 2026/56), the DWP 2026–27 rates, the UC Regulations 2013 and SCP regulation 20.
- It cited a URL for every parameter and showed the working.

**Our figures** are the pinned local model, `policyengine-uk` 2.135.3, from the recorded synthetic fixtures. The validator's transcript is the T3 thread "Blind validation: Scottish CTR for 3 Glasgow households". The liabilities below are illustrative: £1,400 gross, and £1,050 after the 25% discount.

## Results

| Household | Quantity | Model (PE) | Independent | Verdict |
| --- | --- | ---: | ---: | --- |
| Jamie | UC | £10,240.80 | £10,240.51 | **Agrees** (29p: payroll rounding) |
| Jamie | SCP | £1,466.40 | £1,466.40 | **Agrees** |
| Jamie | CTR on £1,050, with UC | £0.00 | £0.00 | **Agrees** |
| Jamie | CTR on £1,050, without UC (≥16 h/week) | £0.00 | £900.71 | **Disagrees** |
| Riley | UC | £4,440.20 | £4,998.80 | Disagrees (tenancy assumption) |
| Riley | CTR on £1,050, with UC | £0.00 | £93.10 | **Disagrees** |
| Riley | CTR on £1,050, without UC | £43.72 | £93.10 (£95.72 on a 52-week basis) | **Disagrees** |
| C (age 20, no UC) | CTR on £1,400 | £986.76 | £1,037.77 (£1,038.76 on a 52-week basis) | **Disagrees** |

## Diagnosis (PE intermediate variables)

**Scottish CTR in the pinned model:**
- **No earnings disregard for single claimants:** the £5/week disregard (Schedule 3) is missing. Adding £5 × 20% × 52 = £52 reproduces the validator's 52-week figure to the penny for Riley without UC (£43.72 → £95.72) and household C (£986.76 → £1,038.76).
- **Child amount missing for lone parents:** Jamie's applicable amount is £4,968.60/year, which is the personal allowance alone. The £109.85/week child amount is not included.
- **Child Benefit counted as income:** Jamie's applicable income of £15,020.50 includes Child Benefit, and the lone-parent disregards are not applied.
- **All of UC counted as income:** Riley's whole childless UC award is counted. Regulation 57 counts only the child element.
- The model also annualises on a 52-week basis, against the regulations' 365-day basis. That accounts for about £1–3/year here.

Together these make the model's CTR unusable as money. Jamie's £0 with UC agrees only because the large errors happen to cancel at that income.

**UC for Riley:** the model treats the student flatmate as a non-dependant in Riley's household and deducts a £1,158.60/year housing contribution on a one-bedroom cap. The validator assumed a joint tenancy at the shared-accommodation rate of £450/month, with no contribution. Both are defensible readings of facts we do not collect (tenancy structure), so this is an unmodelled assumption, not a rate error.

**Rental market area:** the model defaulted to the LOTHIAN area for Glasgow households. Every request now sends `brma=GREATER_GLASGOW`, which is allowlisted and in the recaptured metadata. That changes no output for the bundled profiles.

## Consequences (implemented)

- **CTR money withheld.** Model CTR is never used as money (`UNVALIDATED_OUTPUTS` in `services/decision/assessment.py`):
  - CTR actions carry an unknown value;
  - `council_tax_liability.ctr_annual_pence` is null unless a rule fixes it at zero (exempt or excluded);
  - a reconciliation with status `unresolved` shows the raw model figure and this reason.
- **UC and SCP stay enabled for Jamie,** the primary persona: they agree to within 29p. The values are still labelled model estimates.
- **Re-enabling CTR** needs either a model fix verified against these cases or our own CTR calculation, and then this check rerun.
