# Attribution and licences (B4 freeze)

Public data used by the Glasgow 2026-27 slice, with the attribution text the app and README must carry. Licence terms come from the pack and snapshot manifests; the source and licence check (#12) and the rule review (#11) have landed. Rows marked *reviewed* have had that check but no recorded sign-off, so they must not be shown as verified. Every source is still `unverified_check_before_build`, so assessments stay degraded ([data-sources](data-sources.md)).

## Required attribution text

> Contains public sector information licensed under the Open Government Licence v3.0. Sources: GOV.UK, legislation.gov.uk, mygov.scot, Transport Scotland and The Scottish Government (Council Tax by band 2026-27). Social tariff information © Ofcom copyright, from Ofcom's social tariffs page. Estimates use PolicyEngine UK (AGPL-3.0). Unclaimed is not official advice.

In live mode, where the postcode lookup is used, add: Contains OS data © Crown copyright and database right; contains Royal Mail data © Royal Mail copyright and database right; source: Office for National Statistics licensed under the Open Government Licence v3.0.

## Sources

| Source ID | Publisher | Used for | Licence | Status |
| --- | --- | --- | --- | --- |
| `gov-uk-uc-students` | GOV.UK | UC student gate | OGL v3 | reviewed #11, sign-off pending |
| `uc-regulations-2013-reg-14` | legislation.gov.uk | UC student gate | OGL v3 | reviewed #11, sign-off pending |
| `ctr-scotland-regulations-2021` | legislation.gov.uk | Council Tax Reduction student rules | OGL v3 | reviewed #11, sign-off pending |
| `mygov-council-tax-discounts` | mygov.scot | Council-tax discount route | OGL v3 except graphics ([copyright](https://www.mygov.scot/copyright)) | reviewed #11, sign-off pending |
| `lgfa-1992-section-79` | legislation.gov.uk | Council-tax 25% single person discount | OGL v3 | cited #34, sign-off pending |
| `council-tax-discounts-order-2003` | legislation.gov.uk | Council-tax disregards (SSI 2003/176) | OGL v3 | cited #34, sign-off pending |
| `mygov-scottish-child-payment` | mygov.scot | Scottish Child Payment | OGL v3 except graphics | reviewed #11, sign-off pending |
| `transport-scotland-ypfbt` | Transport Scotland | Free bus travel | OGL v3 | reviewed #11, sign-off pending |
| `ofcom-social-tariffs-guidance` | Ofcom | Broadband social tariffs | Ofcom copyright, not OGL: reproduce accurately, not misleadingly, acknowledged as Ofcom copyright with the title ([copyright](https://www.ofcom.org.uk/about-ofcom/our-website/copyright)) (pack licence corrected from OGL v3 in #28) | checked #12, sign-off pending |
| `gov-scot-council-tax-by-band-2026-27` | Scottish Government | Glasgow band bills (workbook committed unmodified) | OGL v3 | checked #12, sign-off pending |
| `ofcom-social-tariffs` | Ofcom | Broadband offers snapshot (17 Scotland tariffs, page hash only) | as above (snapshot licence corrected from OGL v3 in #30) | checked #12, sign-off pending |
| `postcodes-io` | ONS via postcodes.io | Live postcode-to-council lookup only (not the offline demo) | OGL v3 (ONS Postcode Directory, with the OS and Royal Mail acknowledgements above); postcodes.io software MIT | checked #12, sign-off pending |
| `policyengine` | PolicyEngine | Calculation estimates (not a decision-data source) | AGPL-3.0; source/distribution obligations apply | pinned 2.135.3 |

Glasgow City Council pages block automated access and are linked, never copied or scraped.

## Frozen manifests

`data/sources/manifest.json`, `data/rules/manifest.json` and `data/policyengine/manifest.json` hash every committed public file; adapters refuse a mismatch. Freeze means no edits to these files or their hashes after the B4 handoff except through a reviewed PR. Re-record hashes only with the capture scripts in `services/scripts/`.
