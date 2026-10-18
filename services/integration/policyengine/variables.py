"""PolicyEngine variables the adapter may send or request.

An allowlist, deliberately narrower than the model: anything not listed is rejected
before dispatch. Entity, type, period and enum values come from the captured metadata
snapshot, not from this file. Gates are inputs that only the decision layer's
eligibility gates may set (for example a confirmed student exclusion).
"""

INPUTS = frozenset(
    {
        # person
        "age",
        "employment_income",
        "current_education",
        "would_claim_scp",
        # benunit
        "would_claim_uc",
        "would_claim_child_benefit",
        "would_claim_council_tax_reduction",
        # household
        "region",
        "local_authority",
        "brma",  # rental market area: PE defaults to LOTHIAN, which caps Glasgow rents wrongly
        "rent",
        "council_tax",
        "council_tax_band",
        "savings",
    }
)

GATES = frozenset({"is_uc_eligible"})

OUTPUTS = frozenset(
    {
        "universal_credit",
        "child_benefit",
        "scottish_child_payment",
        "council_tax_reduction",
        "council_tax_reduction_scheme_supported",
        "household_net_income",
    }
)

ALL = INPUTS | GATES | OUTPUTS

# Entity group keys in a PE situation, by entity key in metadata.
ENTITY_GROUPS = {"person": "people", "benunit": "benunits", "household": "households"}
