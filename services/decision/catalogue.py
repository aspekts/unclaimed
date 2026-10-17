"""Entitlement IDs the API accepts in requests.

Provisional until Kay's reviewed catalogue replaces it. Child Benefit is a regression
diagnostic, not a seventh core claim.
"""

CORE_ENTITLEMENT_IDS = frozenset(
    {
        "universal-credit",
        "scottish-child-payment",
        "council-tax-reduction",
        "council-tax-relief",
        "broadband-social-tariff",
        "young-persons-free-bus",
    }
)
DIAGNOSTIC_ENTITLEMENT_IDS = frozenset({"child-benefit"})
ENTITLEMENT_IDS = CORE_ENTITLEMENT_IDS | DIAGNOSTIC_ENTITLEMENT_IDS
