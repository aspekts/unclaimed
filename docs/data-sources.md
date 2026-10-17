# Sources, provenance and refresh

Evidence baseline: supplied context dated 17 October 2026; live behaviour below was checked there, not rechecked here. No snapshots have been committed. URLs are authoritative verification targets, not confirmation of current policy.

| ID / source | Use and independence | Verification | Licence / redistribution |
| --- | --- | --- | --- |
| PE: https://api.policyengine.org/specification and /uk/metadata | Benefit calculations and model metadata | Context live-tested API 3.38.1, model 2.130.1 | policyengine-uk repo believed AGPL-3.0; PyPI licence field empty: **Unverified — check before build**; packaging gate |
| GEO: https://postcodes.io/ | Postcode → council, distinct geography source | Context: G12 8QQ → Glasgow City, no key | Service open source; underlying dataset attribution and redistribution terms **Unverified — check before build** |
| GOV: https://www.gov.uk/api/content/universal-credit | Official guidance, distinct from PE calculations | Context: JSON and public_updated_at work without key | GOV.UK content OGL v3.0 per context; check exceptions on each asset |
| SCOT: https://www.mygov.scot/ | Scottish guidance and NHS/student rules | Context: normal pages allowed by robots; content not verified | Licence per page **Unverified — check before build**; link rather than republish until cleared |
| GCC: https://www.glasgow.gov.uk/ | Council tax and local support | Context: bot challenge; manual curation only | Rule interpretation and source links; copying terms **Unverified — check before build** |
| UNI: https://www.gla.ac.uk/myglasgow/registry/finance/funds/ | University hardship catalogue | **Unverified — check before build** including exact page | Link and original summaries; terms unverified |
| SAAS: https://www.saas.gov.uk/ | Scottish student support | **Unverified — check before build** | Terms unverified |
| RAIL: https://www.16-25railcard.co.uk/ | Eligible fares, price, restrictions | **Unverified — check before build** | Do not mirror commercial content without permission |
| NHS: https://www.nhsinform.scot/ | HC2 / low-income healthcare help | **Unverified — check before build** | Terms unverified |
| OFGEM: https://www.ofgem.gov.uk/ and OFCOM: https://www.ofcom.org.uk/ | Energy schemes and broadband tariff discovery | **Unverified — check before build** | Check each dataset/provider's terms |

The graded two-source path must combine PE calculations with an independently curated official council-tax rule, served by our integration layer. Geography alone is not the evidence for a financial recommendation. A curated dataset is independently sourced guidance, not a second copy of PE output. No synthetic data may appear as real entitlement evidence.

## Manifest and refresh design

Each snapshot/rule needs source_id, exact URL, publisher, jurisdiction, retrieved_at, last_checked_at, effective_from/to, content hash, version, licence, reviewer and verification_status. Retrieval is not legal verification. Store derived predicates and permitted excerpts only; no personal data. Maintain append-only versions and review diffs before publishing a rule pack.

At build: pin model and capture metadata/rates; verify entity mappings and fixture outputs. Daily scheduled conditional GET on permitted guidance endpoints; weekly human review of tariff/rule changes and event-driven review after fiscal announcements. These cadences are proposed. Set per-rule expiry during review; expired rules cannot produce confident amounts. Do not invent a universal policy TTL. Display stale-but-effective public content with a warning; suppress expired numeric rules.

Fallback order: local pinned model → consented hosted adapter with compatible version → partial own-rule assessment. Postcode failure → cached public lookup or manual council selection. Guidance outage → permitted reviewed snapshot, then link-only unknown. No Cloudflare bypass, personal-data scraping or automatic rule updates from changed prose. Organiser permission for collection is **Unverified — check before build**. Offline demo uses labelled synthetic profiles plus vetted public rules, with manifest versions visible.
