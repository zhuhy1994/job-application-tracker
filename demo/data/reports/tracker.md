# Job applications tracker (Alex Demo)

<!-- gen:header -->
**Last synced:** 2026-12-01 (UTC+0, status data) · **Views computed as of:** 2026-12-01 · **Built from:** data 85dc8c295afc, 155 roles · tracker 30.0.0
Day counts are as of 2026-12-01; add the days since then for today. Waiting rules (settings in `meta/sync`, may change): no reply = **New** for 14 days, **Going cold** day 14–45, **Unlikely** from day 45 (referral applications: Going cold day 14–30, Unlikely from day 30); any no-reply role is Unlikely at once when its posting has closed to applications (**posting closed without a reply**, e.g. a Jobstreet "expired" email); **Hiring closed** is different: the company said the role was paused or cancelled; after a reply, 30 days with no new step from the company also = Unlikely. "Unlikely from DATE" = the date that happens.
Terms: **In talks** = in conversation (a reply or interview, clock running); **Alive** = no reply yet (New + Going cold). Counts are applications only: **leads** (roles researched but not applied to) are never counted. Duplicate rule (full version: `docs/manual.md`, "Duplicate check"): same company + same title by meaning (abbreviations expanded, level words like Jr./Senior ignored) = duplicate, don't apply; a flag "rejected ≤30d (clears DATE)" = wait until DATE before another role there.
<!-- /gen:header -->

**How to use this document.** Status views for the owner and for any assistant helping with the search; quote the **Last synced** date above.
- **Role analysis:** read the smaller `brief.md` (header, Snapshot, In progress, Leads, Lead-check digest), then the company's line in *Lead-check digest* before recommending anything; this full document is for rates, Patterns and timelines.
- **Search rounds:** check every lead against *Lead-check digest*, or with `python3 -m tracker lead` for a long list. Every posting already assessed is in `postings.csv`.
- **Analysis:** use `applications.csv` with the data dictionary in `docs/manual.md`; *Patterns* ends with the confounds to state.

This whole document is generated: the blocks between `gen` markers come from the data, the rest from the built-in template in `tracker/reports.py`. Never hand-edit it.

## Snapshot

<!-- gen:snapshot -->
- **155 applications** (155 dated, 0 with unknown application date) at 135 companies
- In talks **3** · Alive **31** (12 new, 19 going cold) · Unlikely **85** · Rejected **35** · Hiring closed **1** (the company said the role was paused or cancelled)
- Of 143 applications at least 14 days old, **45 got any reply**: **16 positive** (interview logged or in conversation) and 29 rejected or closed without an interview.
- Median 17.5 days from applying to rejection/closure (36 dated): 0 within 0-3d, 10 in 4-10d, 20 in 11-30d, 6 at 31d+.
- Tracks: Development 0, Mixed 0, Operations 39, Project / Product 42, Sales 69, Traineeship 5.
- Referral applications: **8** (Blackthorn Software, Cinderhill Software, Foxglove Retail, Glenmoor Foods, Juniper Row Payments, Orbitly, Pennant Logistics, Tessera Cloud).
- Reached interview: **14 roles** — Tessera Cloud (1, unlikely); Bramwell Partners (1, rejected); Brightlane (1, unlikely); Netherby Digital (1, unlikely); Pennant Digital (1, rejected); Civic Digital Office (1, unlikely); Heronsgate Digital (1, rejected); Lumen & Co (1, rejected); Marlowe Retail (1, rejected); Eastmere Analytics (1, unlikely); Fallowfield Systems (1, unlikely); Blackthorn Health (1, rejected); Lindqvist Systems (1, rejected); Payvane (1, in talks).
- Postings log: **14 postings** assessed in 4 search round(s), seen 23 Nov–30 Nov; 5 Tier 1; decisions: apply 6, hold 4, skip 4; statuses set: none; outdated check: 1 Likely outdated, 2 Potentially outdated (checked 1 Dec). Rows: `postings.csv`. Never counted as applications.
<!-- /gen:snapshot -->

## In progress

<!-- gen:progress -->
- **IN TALKS: Rydo** — Strategy and Operations Associate. Applied 16 Nov. 
- **IN TALKS: Payvane** — Operations Analyst. Applied 2 Nov. 
- **IN TALKS: Wren Systems** — Implementation Consultant. Applied 26 Oct. 

**Going cold** (19 roles; no reply after 14 days, counting down to day 45, or day 30 for referrals):
- Kestrel — Ads Sales Specialist · applied 19 Oct · Unlikely from 3 Dec (2 days left)
- Vantage Point Systems — Supply Chain Coordinator · applied 19 Oct · Unlikely from 3 Dec (2 days left)
- Yarrowby Logistics — Inside Sales Representative · applied 20 Oct · Unlikely from 4 Dec (3 days left)
- Dovecote Foods — PMO Analyst · applied 26 Oct · Unlikely from 10 Dec (9 days left)
- Foxglove Retail — Operations Executive · applied 10 Nov · Unlikely from 10 Dec (9 days left)
- Eastmere Retail — Business Development Executive · applied 27 Oct · Unlikely from 11 Dec (10 days left)
- Pennant Health — Key Account Manager · applied 27 Oct · Unlikely from 11 Dec (10 days left)
- Glenmoor Foods — Key Account Manager · applied 13 Nov · Unlikely from 13 Dec (12 days left)
- Cinderhill Partners — Project Coordinator · applied 30 Oct · Unlikely from 14 Dec (13 days left)
- Underhill Retail — Partnerships Executive · applied 31 Oct · Unlikely from 15 Dec (14 days left)
- Bramwell Digital — Partnerships Executive · applied 2 Nov · Unlikely from 17 Dec (16 days left)
- Copperleaf Health — PMO Analyst · applied 3 Nov · Unlikely from 18 Dec (17 days left)
- Bramwell Analytics — Business Operations Associate · applied 6 Nov · Unlikely from 21 Dec (20 days left)
- Elmstead Systems — Business Analyst · applied 6 Nov · Unlikely from 21 Dec (20 days left)
- Harbor Distribution — Key Account Executive · applied 9 Nov · Unlikely from 24 Dec (23 days left)
- Rosemoor Payments — Project Coordinator · applied 9 Nov · Unlikely from 24 Dec (23 days left)
- Thornbury Retail — Customer Success Manager · applied 10 Nov · Unlikely from 25 Dec (24 days left)
- Alderpoint Systems — Implementation Specialist · applied 13 Nov · Unlikely from 28 Dec (27 days left)
- Thornbury Partners — Key Account Manager · applied 13 Nov · Unlikely from 28 Dec (27 days left)

**New** (12 roles; applied under 14 days ago):
- Blackthorn Software — Operations Executive · applied 1 Dec (0 days ago) · countdown starts 15 Dec · Unlikely from 31 Dec
- Wexcombe Partners — Key Account Manager · applied 27 Nov (4 days ago) · countdown starts 11 Dec · Unlikely from 11 Jan
- Tessera Cloud — Solutions Consultant · applied 25 Nov (6 days ago) · countdown starts 9 Dec · Unlikely from 9 Jan
- Glasshouse Studio — Project Coordinator · applied 23 Nov (8 days ago) · countdown starts 7 Dec · Unlikely from 7 Jan
- Netherby Analytics — Revenue Operations Analyst · applied 23 Nov (8 days ago) · countdown starts 7 Dec · Unlikely from 7 Jan
- Sablewood Foods — Operations Analyst · applied 23 Nov (8 days ago) · countdown starts 7 Dec · Unlikely from 7 Jan
- Underhill Payments — Partnerships Executive · applied 21 Nov (10 days ago) · countdown starts 5 Dec · Unlikely from 5 Jan
- Vantage Point Health — Revenue Operations Analyst · applied 21 Nov (10 days ago) · countdown starts 5 Dec · Unlikely from 5 Jan
- Brightlane — Program Manager · applied 20 Nov (11 days ago) · countdown starts 4 Dec · Unlikely from 4 Jan
- Kingsmead Logistics — Partnerships Executive · applied 20 Nov (11 days ago) · countdown starts 4 Dec · Unlikely from 4 Jan
- Greystoke Software — Operations Executive · applied 18 Nov (13 days ago) · countdown starts 2 Dec · Unlikely from 2 Jan
- Juniper Row Payments — Business Development Executive · applied 18 Nov (13 days ago) · countdown starts 2 Dec · Unlikely from 2 Jan
<!-- /gen:progress -->

## By company

<!-- gen:company -->
One row per company, latest application first. Use it before recommending or applying: it shows what was already sent there and how it went.
Flags: **4+ roles** = many roles at one company (rule: fewer per company); **rejected ≤30d** = a rejection in the last 30 days (with the date the flag clears); **silent** = every matured application there has had no reply; **live** = something still Active or Alive.

| Company | Key | Type | Roles | Last applied | Now | Any reply / positive | Referral | Flags |
|---|---|---|---|---|---|---|---|---|
| Blackthorn Software | blackthorn-software | tech_mnc | 1 | 1 Dec | Alive 1 | 0 / 0 | Yes | live |
| Wexcombe Partners | wexcombe-partners | consulting | 1 | 27 Nov | Alive 1 | 0 / 0 |  | live |
| Tessera Cloud | tessera-cloud | tech_mnc | 2 | 25 Nov | Alive 1, Unlikely 1 | 1 / 1 | Yes | live |
| Sablewood Foods | sablewood-foods | other_mnc | 1 | 23 Nov | Alive 1 | 0 / 0 |  | live |
| Netherby Analytics | netherby-analytics | startup_scaleup | 1 | 23 Nov | Alive 1 | 0 / 0 |  | live |
| Glasshouse Studio | glasshouse-studio | local_company | 1 | 23 Nov | Alive 1 | 0 / 0 |  | live |
| Vantage Point Health | vantage-point-health | other_mnc | 1 | 21 Nov | Alive 1 | 0 / 0 |  | live |
| Underhill Payments | underhill-payments | startup_scaleup | 1 | 21 Nov | Alive 1 | 0 / 0 |  | live |
| Kingsmead Logistics | kingsmead-logistics | local_company | 1 | 20 Nov | Alive 1 | 0 / 0 |  | live |
| Brightlane | brightlane | big_tech | 4 | 20 Nov | Alive 1, Unlikely 2, Rejected 1 | 2 / 1 |  | 4+ roles, live |
| Juniper Row Payments | juniper-row-payments | startup_scaleup | 4 | 18 Nov | Alive 1, Unlikely 3 | 0 / 0 | Yes | 4+ roles, silent, live |
| Greystoke Software | greystoke-software | tech_mnc | 1 | 18 Nov | Alive 1 | 0 / 0 |  | live |
| Rydo | rydo | big_tech | 1 | 16 Nov | IN TALKS 1 | 1 / 1 |  | live |
| Thornbury Partners | thornbury-partners | consulting | 1 | 13 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Glenmoor Foods | glenmoor-foods | other_mnc | 1 | 13 Nov | Alive 1 | 0 / 0 | Yes | silent, live |
| Alderpoint Systems | alderpoint-systems | tech_mnc | 1 | 13 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Netherby Software | netherby-software | tech_mnc | 1 | 12 Nov | Rejected 1 | 1 / 0 |  | rejected ≤30d (clears 22 Dec) |
| Thornbury Retail | thornbury-retail | local_company | 1 | 10 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Foxglove Retail | foxglove-retail | local_company | 1 | 10 Nov | Alive 1 | 0 / 0 | Yes | silent, live |
| Thornbury Foods | thornbury-foods | other_mnc | 1 | 9 Nov | Rejected 1 | 1 / 0 |  | rejected ≤30d (clears 23 Dec) |
| Rosemoor Payments | rosemoor-payments | startup_scaleup | 1 | 9 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Harbor Distribution | harbor-distribution | local_company | 1 | 9 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Elmstead Systems | elmstead-systems | tech_mnc | 1 | 6 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Bramwell Analytics | bramwell-analytics | startup_scaleup | 1 | 6 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Inchbrook Partners | inchbrook-partners | consulting | 5 | 4 Nov | Unlikely 3, Rejected 2 | 2 / 0 |  | 4+ roles, rejected ≤30d (clears 30 Dec) |
| Copperleaf Health | copperleaf-health | other_mnc | 1 | 3 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Payvane | payvane | tech_mnc | 1 | 2 Nov | IN TALKS 1 | 1 / 1 |  | live |
| Bramwell Digital | bramwell-digital | startup_scaleup | 1 | 2 Nov | Alive 1 | 0 / 0 |  | silent, live |
| Underhill Retail | underhill-retail | local_company | 1 | 31 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Cinderhill Partners | cinderhill-partners | consulting | 1 | 30 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Pennant Health | pennant-health | other_mnc | 1 | 27 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Eastmere Retail | eastmere-retail | local_company | 1 | 27 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Yarrowby Payments | yarrowby-payments | startup_scaleup | 1 | 26 Oct | Rejected 1 | 1 / 0 |  | rejected ≤30d (clears 2 Dec) |
| Wren Systems | wren-systems | startup_scaleup | 1 | 26 Oct | IN TALKS 1 | 1 / 1 |  | live |
| Dovecote Foods | dovecote-foods | other_mnc | 1 | 26 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Ashcombe Partners | ashcombe-partners | consulting | 1 | 22 Oct | Rejected 1 | 1 / 0 |  | rejected ≤30d (clears 8 Dec) |
| Yarrowby Logistics | yarrowby-logistics | local_company | 1 | 20 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Vantage Point Systems | vantage-point-systems | tech_mnc | 1 | 19 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Sablewood Payments | sablewood-payments | startup_scaleup | 1 | 19 Oct | Rejected 1 | 1 / 0 |  | rejected ≤30d (clears 5 Dec) |
| Kestrel | kestrel | big_tech | 1 | 19 Oct | Alive 1 | 0 / 0 |  | silent, live |
| Wexcombe Systems | wexcombe-systems | tech_mnc | 1 | 17 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Ashcombe Logistics | ashcombe-logistics | local_company | 1 | 15 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Cinderhill Health | cinderhill-health | other_mnc | 1 | 13 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Vantage Point Digital | vantage-point-digital | startup_scaleup | 1 | 12 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Rosemoor Health | rosemoor-health | other_mnc | 1 | 12 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Pennant Logistics | pennant-logistics | local_company | 1 | 12 Oct | Unlikely 1 | 0 / 0 | Yes | silent |
| Meridian Bank | meridian-bank | other_mnc | 1 | 12 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Lindqvist Systems | lindqvist-systems | tech_mnc | 4 | 9 Oct | Unlikely 3, Rejected 1 | 1 / 1 |  | 4+ roles |
| Thornbury Logistics | thornbury-logistics | local_company | 1 | 8 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Kingsmead Systems | kingsmead-systems | tech_mnc | 1 | 8 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Orbitly | orbitly | big_tech | 2 | 5 Oct | Unlikely 1, Rejected 1 | 1 / 0 | Yes |  |
| Glenmoor Payments | glenmoor-payments | startup_scaleup | 1 | 5 Oct | Unlikely 1 | 0 / 0 |  | silent |
| Hartwell Health | hartwell-health | other_mnc | 5 | 30 Sep | Unlikely 4, Rejected 1 | 1 / 0 |  | 4+ roles |
| Alderpoint Foods | alderpoint-foods | other_mnc | 1 | 30 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Glenmoor Analytics | glenmoor-analytics | startup_scaleup | 1 | 28 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Fallowfield Analytics | fallowfield-analytics | startup_scaleup | 1 | 28 Sep | Rejected 1 | 1 / 0 |  |  |
| Dovecote Analytics | dovecote-analytics | startup_scaleup | 1 | 26 Sep | Rejected 1 | 1 / 0 |  |  |
| Greystoke Partners | greystoke-partners | consulting | 1 | 24 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Eastmere Foods | eastmere-foods | other_mnc | 1 | 22 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Fallowfield Health | fallowfield-health | other_mnc | 1 | 21 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Elmstead Payments | elmstead-payments | startup_scaleup | 1 | 21 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Blackthorn Partners | blackthorn-partners | consulting | 1 | 21 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Greystoke Analytics | greystoke-analytics | startup_scaleup | 1 | 19 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Elmstead Analytics | elmstead-analytics | startup_scaleup | 1 | 19 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Foxglove Foods | foxglove-foods | other_mnc | 1 | 18 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Driftwood Logistics | driftwood-logistics | local_company | 1 | 17 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Ashcombe Software | ashcombe-software | tech_mnc | 1 | 17 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Rosemoor Digital | rosemoor-digital | startup_scaleup | 1 | 16 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Blackthorn Health | blackthorn-health | other_mnc | 1 | 16 Sep | Rejected 1 | 1 / 1 |  |  |
| Saltmarsh Games | saltmarsh-games | startup_scaleup | 1 | 14 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Oakhurst Digital | oakhurst-digital | startup_scaleup | 1 | 12 Sep | Rejected 1 | 1 / 0 |  |  |
| Sablewood Analytics | sablewood-analytics | startup_scaleup | 1 | 10 Sep | Rejected 1 | 1 / 0 |  |  |
| Cinderhill Systems | cinderhill-systems | tech_mnc | 1 | 10 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Greystoke Health | greystoke-health | other_mnc | 1 | 9 Sep | Rejected 1 | 1 / 0 |  |  |
| Quayside Health | quayside-health | other_mnc | 1 | 7 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Netherby Partners | netherby-partners | consulting | 1 | 7 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Copperleaf Foods | copperleaf-foods | other_mnc | 1 | 7 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Rosemoor Analytics | rosemoor-analytics | startup_scaleup | 1 | 3 Sep | Rejected 1 | 1 / 0 |  |  |
| Glenmoor Health | glenmoor-health | other_mnc | 1 | 3 Sep | Unlikely 1 | 0 / 0 |  | silent |
| Fallowfield Systems | fallowfield-systems | tech_mnc | 1 | 3 Sep | Unlikely 1 | 1 / 1 |  |  |
| Eastmere Analytics | eastmere-analytics | startup_scaleup | 1 | 1 Sep | Unlikely 1 | 1 / 1 |  |  |
| Cinderhill Digital | cinderhill-digital | startup_scaleup | 1 | 31 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Oakhurst Foods | oakhurst-foods | other_mnc | 1 | 29 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Quarry Lane Analytics | quarry-lane-analytics | startup_scaleup | 1 | 27 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Yarrowby Retail | yarrowby-retail | local_company | 1 | 26 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Marlowe Retail | marlowe-retail | local_company | 2 | 26 Aug | Unlikely 1, Rejected 1 | 1 / 1 |  |  |
| Greystoke Foods | greystoke-foods | other_mnc | 1 | 25 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Cinderhill Software | cinderhill-software | tech_mnc | 1 | 25 Aug | Rejected 1 | 1 / 0 | Yes |  |
| Pinecrest Retail | pinecrest-retail | local_company | 1 | 24 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Vantage Point Logistics | vantage-point-logistics | local_company | 1 | 20 Aug | Rejected 1 | 1 / 0 |  |  |
| Lumen & Co | lumen-co | consulting | 1 | 17 Aug | Rejected 1 | 1 / 1 |  |  |
| Heronsgate Digital | heronsgate-digital | startup_scaleup | 1 | 17 Aug | Rejected 1 | 1 / 1 |  |  |
| Northwind Pay | northwind-pay | tech_mnc | 1 | 10 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Glenmoor Systems | glenmoor-systems | tech_mnc | 1 | 7 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Foxglove Partners | foxglove-partners | consulting | 1 | 7 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Underhill Software | underhill-software | tech_mnc | 1 | 6 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Underhill Digital | underhill-digital | startup_scaleup | 1 | 4 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Netherby Payments | netherby-payments | startup_scaleup | 1 | 4 Aug | Rejected 1 | 1 / 0 |  |  |
| Kingsmead Retail | kingsmead-retail | local_company | 1 | 3 Aug | Rejected 1 | 1 / 0 |  |  |
| Civic Digital Office | civic-digital-office | government | 1 | 3 Aug | Unlikely 1 | 1 / 1 |  |  |
| Rosemoor Partners | rosemoor-partners | consulting | 1 | 1 Aug | Unlikely 1 | 0 / 0 |  | silent |
| Pennant Digital | pennant-digital | startup_scaleup | 1 | 30 Jul | Rejected 1 | 1 / 1 |  |  |
| Blackthorn Analytics | blackthorn-analytics | startup_scaleup | 1 | 30 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Thornbury Health | thornbury-health | other_mnc | 1 | 28 Jul | Rejected 1 | 1 / 0 |  |  |
| Blackthorn Payments | blackthorn-payments | startup_scaleup | 1 | 28 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Greystoke Logistics | greystoke-logistics | local_company | 1 | 27 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Pennant Systems | pennant-systems | tech_mnc | 1 | 24 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Vantage Point Retail | vantage-point-retail | local_company | 1 | 23 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Underhill Partners | underhill-partners | consulting | 1 | 22 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Bramwell Retail | bramwell-retail | local_company | 1 | 22 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Fernway | fernway | startup_scaleup | 1 | 20 Jul | Hiring closed 1 | 1 / 0 |  |  |
| Wexcombe Foods | wexcombe-foods | other_mnc | 1 | 17 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Copperleaf Logistics | copperleaf-logistics | local_company | 1 | 16 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Sablewood Digital | sablewood-digital | startup_scaleup | 1 | 15 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Elmstead Logistics | elmstead-logistics | local_company | 1 | 15 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Netherby Digital | netherby-digital | startup_scaleup | 1 | 14 Jul | Unlikely 1 | 1 / 1 |  |  |
| Fallowfield Partners | fallowfield-partners | consulting | 1 | 13 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Bramwell Partners | bramwell-partners | consulting | 1 | 13 Jul | Rejected 1 | 1 / 1 |  |  |
| Elmstead Software | elmstead-software | tech_mnc | 1 | 10 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Yarrowby Systems | yarrowby-systems | tech_mnc | 1 | 8 Jul | Rejected 1 | 1 / 0 |  |  |
| Quarry Lane Payments | quarry-lane-payments | startup_scaleup | 1 | 8 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Underhill Health | underhill-health | other_mnc | 1 | 6 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Elmstead Foods | elmstead-foods | other_mnc | 1 | 4 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Heronsgate Partners | heronsgate-partners | consulting | 1 | 2 Jul | Rejected 1 | 1 / 0 |  |  |
| Harbourline Logistics | harbourline-logistics | local_company | 1 | 2 Jul | Unlikely 1 | 0 / 0 |  | silent |
| Driftwood Foods | driftwood-foods | other_mnc | 1 | 29 Jun | Unlikely 1 | 0 / 0 |  | silent |
| Eastmere Systems | eastmere-systems | tech_mnc | 1 | 27 Jun | Rejected 1 | 1 / 0 |  |  |
| Pennant Foods | pennant-foods | other_mnc | 1 | 25 Jun | Unlikely 1 | 0 / 0 |  | silent |
| Kitewell | kitewell | local_company | 1 | 22 Jun | Rejected 1 | 1 / 0 |  |  |
| Bramwell Systems | bramwell-systems | tech_mnc | 1 | 20 Jun | Rejected 1 | 1 / 0 |  |  |
| Yarrowby Health | yarrowby-health | other_mnc | 1 | 17 Jun | Rejected 1 | 1 / 0 |  |  |
| Quarry Lane Foods | quarry-lane-foods | other_mnc | 1 | 15 Jun | Unlikely 1 | 0 / 0 |  | silent |
| Orchard Analytics | orchard-analytics | startup_scaleup | 1 | 15 Jun | Unlikely 1 | 0 / 0 |  | silent |
| Dovecote Partners | dovecote-partners | consulting | 1 | 4 Jun | Unlikely 1 | 0 / 0 |  | silent |
| Eastmere Software | eastmere-software | tech_mnc | 1 | 2 Jun | Rejected 1 | 1 / 0 |  |  |
<!-- /gen:company -->

## Leads (roles researched, applied or not)

Roles looked into in a research conversation, applied or not. Never counted as applications. Pay, CV notes and open questions per lead are here.

<!-- gen:leadsfull -->
3 leads (2 not applied yet). A lead is a role researched in a conversation; it never counts as an application. Applied ones link to their tracker row.

- **Saltmarsh Games** — Community Partnerships Manager · looked at · posting · Tier 3 · decision: hold (28 Nov) · seen 28 Nov
  - Note: Waiting to hear on the earlier Saltmarsh application first.
  - Sources: [Role research, late November](inbox/2026-11-28-research.json)
- **Fernway** — Partnerships Lead · in talks · recruiter via Northstar Talent (agency) · Tier 2 · seen 28 Nov
  - Pay: Recruiter quoted 6,500 to 7,500 a month (recruiter, )
  - Open questions: Is the team regional or local?
  - Sources: [Role research, late November](inbox/2026-11-28-research.json)

**Applied, skipped or archived**
- **Brightlane** — Program Manager · applied (2026-11-20) · posting · Tier 1 · decision: apply (28 Nov) · seen 28 Nov
  - Note: Fits the partnerships background; applied the same week.
  - Sources: [Role research, late November](inbox/2026-11-28-research.json)
<!-- /gen:leadsfull -->

## Lead-check digest (every title applied to, by company)

<!-- gen:digest -->
Applications, leads (roles researched but not applied to) and postings from search rounds not applied to. For a duplicate check by hand (up to about 10 leads): find the company by key or alias, compare the new title with every title below by meaning, then apply the duplicate rule in `docs/manual.md`. A–Z by key. Status: new / going cold / unlikely / IN TALKS / rejected / hiring closed, as of the date in the header.

- **alderpoint-foods** (Alderpoint Foods) · other_mnc · flags: silent
  30 Sep Project Coordinator (unlikely)
- **alderpoint-systems** (Alderpoint Systems) · tech_mnc · flags: silent, live
  13 Nov Implementation Specialist (going cold)
- **ashcombe-logistics** (Ashcombe Logistics) · local_company · flags: silent
  15 Oct PMO Analyst (unlikely)
- **ashcombe-partners** (Ashcombe Partners) · consulting · flags: rejected ≤30d (clears 8 Dec)
  22 Oct Inside Sales Representative (rejected)
- **ashcombe-software** (Ashcombe Software) · tech_mnc · flags: silent
  17 Sep Partnerships Executive (unlikely)
- **ashgrove-energy-advisory** (Ashgrove Energy Advisory) · no applications
  Project Coordinator / Analyst (posting seen 23 Nov, Tier 1, decision: apply)
- **blackthorn-analytics** (Blackthorn Analytics) · startup_scaleup · flags: silent
  30 Jul Management Associate Programme (unlikely)
- **blackthorn-health** (Blackthorn Health) · other_mnc
  16 Sep Implementation Specialist (rejected)
- **blackthorn-partners** (Blackthorn Partners) · consulting · flags: silent
  21 Sep Operations Analyst (unlikely)
- **blackthorn-payments** (Blackthorn Payments) · startup_scaleup · flags: silent
  28 Jul Partnerships Executive (unlikely)
- **blackthorn-software** (Blackthorn Software) · tech_mnc · flags: live · referral
  1 Dec Operations Executive (new)
- **bramwell-analytics** (Bramwell Analytics) · startup_scaleup · flags: silent, live
  6 Nov Business Operations Associate (going cold)
- **bramwell-digital** (Bramwell Digital) · startup_scaleup · flags: silent, live
  2 Nov Partnerships Executive (going cold)
- **bramwell-partners** (Bramwell Partners) · consulting
  13 Jul Project Coordinator (rejected)
- **bramwell-retail** (Bramwell Retail) · local_company · flags: silent
  22 Jul Management Associate Programme (unlikely)
- **bramwell-systems** (Bramwell Systems) · tech_mnc
  20 Jun Inside Sales Representative (rejected)
- **brightlane** (Brightlane) · big_tech · also matches: brightlane-labs · related: northwind-pay · flags: 4+ roles, live
  20 Nov Program Manager (new); 14 Jul Account Manager, SMB (unlikely); 8 Jun Merchant Operations Analyst (unlikely); 8 Jun Partnerships Manager (rejected)
- **brookvale-media** (Brookvale Media) · no applications
  Operations Coordinator (posting seen 23 Nov, Tier 2, decision: hold)
- **cinderhill-digital** (Cinderhill Digital) · startup_scaleup · flags: silent
  31 Aug Key Account Manager (unlikely)
- **cinderhill-health** (Cinderhill Health) · other_mnc · flags: silent
  13 Oct Key Account Manager (unlikely)
- **cinderhill-partners** (Cinderhill Partners) · consulting · flags: silent, live
  30 Oct Project Coordinator (going cold)
- **cinderhill-software** (Cinderhill Software) · tech_mnc · referral
  25 Aug Account Executive (rejected)
- **cinderhill-systems** (Cinderhill Systems) · tech_mnc · flags: silent
  10 Sep Associate Product Manager (unlikely)
- **civic-digital-office** (Civic Digital Office) · government
  3 Aug Digital Services Officer (unlikely)
- **copperleaf-foods** (Copperleaf Foods) · other_mnc · flags: silent
  7 Sep Project Coordinator (unlikely)
- **copperleaf-health** (Copperleaf Health) · other_mnc · flags: silent, live
  3 Nov PMO Analyst (going cold)
- **copperleaf-logistics** (Copperleaf Logistics) · local_company · flags: silent
  16 Jul Inside Sales Representative (unlikely)
- **corvane-motion** (Corvane Motion) · no applications
  PMO Analyst (posting seen 23 Nov, Tier 2, decision: hold)
- **dovecote-analytics** (Dovecote Analytics) · startup_scaleup
  26 Sep Supply Chain Coordinator (rejected)
- **dovecote-foods** (Dovecote Foods) · other_mnc · flags: silent, live
  26 Oct PMO Analyst (going cold)
- **dovecote-partners** (Dovecote Partners) · consulting · flags: silent
  4 Jun Key Account Manager (unlikely)
- **driftwood-foods** (Driftwood Foods) · other_mnc · flags: silent
  29 Jun Key Account Manager (unlikely)
- **driftwood-logistics** (Driftwood Logistics) · local_company · flags: silent
  17 Sep Partnerships Executive (unlikely)
- **eastmere-analytics** (Eastmere Analytics) · startup_scaleup
  1 Sep Supply Chain Coordinator (unlikely)
- **eastmere-foods** (Eastmere Foods) · other_mnc · flags: silent
  22 Sep Business Development Executive (unlikely)
- **eastmere-retail** (Eastmere Retail) · local_company · flags: silent, live
  27 Oct Business Development Executive (going cold)
- **eastmere-software** (Eastmere Software) · tech_mnc
  2 Jun PMO Analyst (rejected)
- **eastmere-systems** (Eastmere Systems) · tech_mnc
  27 Jun Key Account Manager (rejected)
- **elmstead-analytics** (Elmstead Analytics) · startup_scaleup · flags: silent
  19 Sep Partnerships Executive (unlikely)
- **elmstead-foods** (Elmstead Foods) · other_mnc · flags: silent
  4 Jul Inside Sales Representative (unlikely)
- **elmstead-logistics** (Elmstead Logistics) · local_company · flags: silent
  15 Jul Business Analyst (unlikely)
- **elmstead-payments** (Elmstead Payments) · startup_scaleup · flags: silent
  21 Sep Product Operations Specialist (unlikely)
- **elmstead-software** (Elmstead Software) · tech_mnc · flags: silent
  10 Jul Business Analyst (unlikely)
- **elmstead-systems** (Elmstead Systems) · tech_mnc · flags: silent, live
  6 Nov Business Analyst (going cold)
- **fallowfield-analytics** (Fallowfield Analytics) · startup_scaleup
  28 Sep Partnerships Executive (rejected)
- **fallowfield-health** (Fallowfield Health) · other_mnc · flags: silent
  21 Sep Operations Analyst (unlikely)
- **fallowfield-partners** (Fallowfield Partners) · consulting · flags: silent
  13 Jul Partnerships Executive (unlikely)
- **fallowfield-systems** (Fallowfield Systems) · tech_mnc
  3 Sep Supply Chain Coordinator (unlikely)
- **fernway** (Fernway) · startup_scaleup
  20 Jul Product Operations Specialist (hiring closed); Partnerships Lead (lead, in talks, not applied, seen 28 Nov)
- **foxglove-foods** (Foxglove Foods) · other_mnc · flags: silent
  18 Sep Operations Executive (unlikely)
- **foxglove-partners** (Foxglove Partners) · consulting · flags: silent
  7 Aug Customer Success Manager (unlikely)
- **foxglove-retail** (Foxglove Retail) · local_company · flags: silent, live · referral
  10 Nov Operations Executive (going cold)
- **glasshouse-studio** (Glasshouse Studio) · local_company · flags: live
  23 Nov Project Coordinator (new)
- **glenmoor-analytics** (Glenmoor Analytics) · startup_scaleup · flags: silent
  28 Sep Business Development Executive (unlikely)
- **glenmoor-foods** (Glenmoor Foods) · other_mnc · flags: silent, live · referral
  13 Nov Key Account Manager (going cold)
- **glenmoor-health** (Glenmoor Health) · other_mnc · flags: silent
  3 Sep Supply Chain Coordinator (unlikely)
- **glenmoor-payments** (Glenmoor Payments) · startup_scaleup · flags: silent
  5 Oct PMO Analyst (unlikely)
- **glenmoor-systems** (Glenmoor Systems) · tech_mnc · flags: silent
  7 Aug Business Operations Associate (unlikely)
- **greystoke-analytics** (Greystoke Analytics) · startup_scaleup · flags: silent
  19 Sep Strategy and Operations Analyst (unlikely)
- **greystoke-foods** (Greystoke Foods) · other_mnc · flags: silent
  25 Aug Account Executive (unlikely)
- **greystoke-health** (Greystoke Health) · other_mnc
  9 Sep Customer Success Manager (rejected)
- **greystoke-logistics** (Greystoke Logistics) · local_company · flags: silent
  27 Jul Business Development Executive (unlikely)
- **greystoke-partners** (Greystoke Partners) · consulting · flags: silent
  24 Sep Customer Success Manager (unlikely)
- **greystoke-software** (Greystoke Software) · tech_mnc · flags: live
  18 Nov Operations Executive (new)
- **harbor-distribution** (Harbor Distribution) · local_company · flags: silent, live
  9 Nov Key Account Executive (going cold)
- **harbourline-logistics** (Harbourline Logistics) · local_company · flags: silent
  2 Jul Operations Executive (unlikely); Operations Executive (posting seen 30 Nov, Tier 3, decision: skip, Potentially outdated)
- **hartwell-health** (Hartwell Health) · other_mnc · flags: 4+ roles
  30 Sep Project Coordinator (rejected); 4 Sep Revenue Operations Analyst (unlikely); 11 Aug Partnerships Executive (unlikely); 3 Aug PMO Analyst (unlikely); 11 Jul Supply Chain Coordinator (unlikely)
- **heronsgate-digital** (Heronsgate Digital) · startup_scaleup
  17 Aug Associate Product Manager (rejected)
- **heronsgate-partners** (Heronsgate Partners) · consulting
  2 Jul Business Development Executive (rejected)
- **hollin-learning** (Hollin Learning) · no applications
  Operations Analytics Manager (posting seen 30 Nov, Tier 2, decision: hold)
- **inchbrook-partners** (Inchbrook Partners) · consulting · flags: 4+ roles, rejected ≤30d (clears 30 Dec)
  4 Nov Graduate Trainee, Commercial (rejected); 17 Aug Customer Success Manager (unlikely); 5 Aug Key Account Manager (unlikely); 23 Jul Business Analyst (rejected); 30 Jun Revenue Operations Analyst (unlikely)
- **juniper-row-payments** (Juniper Row Payments) · startup_scaleup · flags: 4+ roles, silent, live · referral
  18 Nov Business Development Executive (new); 15 Oct Product Operations Specialist (unlikely); 8 Sep Partnerships Executive (unlikely); 28 Jul Business Analyst (unlikely)
- **kestrel** (Kestrel) · big_tech · flags: silent, live
  19 Oct Ads Sales Specialist (going cold)
- **kingsmead-logistics** (Kingsmead Logistics) · local_company · flags: live
  20 Nov Partnerships Executive (new)
- **kingsmead-retail** (Kingsmead Retail) · local_company
  3 Aug Revenue Operations Analyst (rejected)
- **kingsmead-systems** (Kingsmead Systems) · tech_mnc · flags: silent
  8 Oct Inside Sales Representative (unlikely)
- **kitewell** (Kitewell) · local_company
  22 Jun Business Operations Associate (rejected)
- **larkfield-foods** (Larkfield Foods) · no applications
  Customer Operations Excellence Analyst (posting seen 23 Nov, Tier 1, decision: apply)
- **lindqvist-systems** (Lindqvist Systems) · tech_mnc · flags: 4+ roles
  9 Oct PMO Analyst (unlikely); 5 Oct Strategy and Operations Analyst (unlikely); 16 Sep Key Account Manager (rejected); 8 Jun Inside Sales Representative (unlikely)
- **lumen-co** (Lumen & Co) · consulting
  17 Aug Client Partner (rejected)
- **lumenhall-data** (Lumenhall Data) · no applications
  Client Success Manager, Partnerships (posting seen 30 Nov, Tier 1, decision: apply)
- **marlowe-retail** (Marlowe Retail) · local_company
  26 Aug Key Account Manager (rejected); 20 Aug Revenue Operations Analyst (unlikely)
- **meridian-bank** (Meridian Bank) · other_mnc · flags: silent
  12 Oct Graduate Associate Programme (unlikely)
- **meridian-pharma-supply** (Meridian Pharma Supply) · no applications
  Sales Operations and Projects Coordinator (posting seen 23 Nov, Tier 3, decision: skip, Potentially outdated)
- **netherby-analytics** (Netherby Analytics) · startup_scaleup · flags: live
  23 Nov Revenue Operations Analyst (new)
- **netherby-digital** (Netherby Digital) · startup_scaleup
  14 Jul Customer Operations Specialist (unlikely)
- **netherby-partners** (Netherby Partners) · consulting · flags: silent
  7 Sep Partnerships Executive (unlikely)
- **netherby-payments** (Netherby Payments) · startup_scaleup
  4 Aug PMO Analyst (rejected)
- **netherby-software** (Netherby Software) · tech_mnc · flags: rejected ≤30d (clears 22 Dec)
  12 Nov Account Executive (rejected)
- **northwind-pay** (Northwind Pay) · tech_mnc · flags: silent
  10 Aug Revenue Operations Analyst (unlikely)
- **oakhurst-digital** (Oakhurst Digital) · startup_scaleup
  12 Sep Inside Sales Representative (rejected)
- **oakhurst-foods** (Oakhurst Foods) · other_mnc · flags: silent
  29 Aug Operations Executive (unlikely)
- **orbitly** (Orbitly) · big_tech · referral
  5 Oct Account Executive (unlikely); 21 Sep Trust and Safety Operations Specialist (rejected)
- **orchard-analytics** (Orchard Analytics) · startup_scaleup · flags: silent
  15 Jun Customer Success Manager (unlikely)
- **payvane** (Payvane) · tech_mnc · flags: live
  2 Nov Operations Analyst (IN TALKS)
- **pennant-digital** (Pennant Digital) · startup_scaleup
  30 Jul Account Executive (rejected)
- **pennant-foods** (Pennant Foods) · other_mnc · flags: silent
  25 Jun Strategy and Operations Analyst (unlikely)
- **pennant-health** (Pennant Health) · other_mnc · flags: silent, live
  27 Oct Key Account Manager (going cold)
- **pennant-logistics** (Pennant Logistics) · local_company · flags: silent · referral
  12 Oct Management Associate Programme (unlikely)
- **pennant-systems** (Pennant Systems) · tech_mnc · flags: silent
  24 Jul Product Operations Specialist (unlikely)
- **pinecrest-retail** (Pinecrest Retail) · local_company · flags: silent
  24 Aug E-commerce Executive (unlikely, posting closed)
- **quarry-lane-analytics** (Quarry Lane Analytics) · startup_scaleup · flags: silent
  27 Aug Customer Operations Specialist (unlikely)
- **quarry-lane-foods** (Quarry Lane Foods) · other_mnc · flags: silent
  15 Jun Associate Product Manager (unlikely)
- **quarry-lane-payments** (Quarry Lane Payments) · startup_scaleup · flags: silent
  8 Jul Customer Success Manager (unlikely)
- **quayside-health** (Quayside Health) · other_mnc · flags: silent
  7 Sep Operations Coordinator (unlikely); Business Operations Analyst (posting seen 30 Nov, Tier 2, decision: hold)
- **quillon-health-partners** (Quillon Health Partners) · no applications
  Patient Services Operations Lead (posting seen 30 Nov, Tier 3, decision: skip)
- **rosemoor-analytics** (Rosemoor Analytics) · startup_scaleup
  3 Sep Account Executive (rejected)
- **rosemoor-digital** (Rosemoor Digital) · startup_scaleup · flags: silent
  16 Sep Business Analyst (unlikely)
- **rosemoor-health** (Rosemoor Health) · other_mnc · flags: silent
  12 Oct Customer Success Manager (unlikely)
- **rosemoor-partners** (Rosemoor Partners) · consulting · flags: silent
  1 Aug PMO Analyst (unlikely)
- **rosemoor-payments** (Rosemoor Payments) · startup_scaleup · flags: silent, live
  9 Nov Project Coordinator (going cold)
- **rydo** (Rydo) · big_tech · flags: live
  16 Nov Strategy and Operations Associate (IN TALKS)
- **sablewood-analytics** (Sablewood Analytics) · startup_scaleup
  10 Sep Project Coordinator (rejected)
- **sablewood-digital** (Sablewood Digital) · startup_scaleup · flags: silent
  15 Jul Strategy and Operations Analyst (unlikely)
- **sablewood-foods** (Sablewood Foods) · other_mnc · flags: live
  23 Nov Operations Analyst (new)
- **sablewood-payments** (Sablewood Payments) · startup_scaleup · flags: rejected ≤30d (clears 5 Dec)
  19 Oct Inside Sales Representative (rejected)
- **saltmarsh-games** (Saltmarsh Games) · startup_scaleup · flags: silent
  14 Sep Partnerships Associate (unlikely); Community Partnerships Manager (lead, not applied, seen 28 Nov)
- **stratacore-software** (Stratacore Software) · no applications
  Partner Success Manager (posting seen 30 Nov, Tier 2, decision: skip, Likely outdated)
- **tessera-cloud** (Tessera Cloud) · tech_mnc · flags: live · referral
  25 Nov Solutions Consultant (new); 9 Jul Sales Development Representative (unlikely); Customer Success Manager (posting seen 30 Nov, Tier 1, decision: apply)
- **thornbury-foods** (Thornbury Foods) · other_mnc · flags: rejected ≤30d (clears 23 Dec)
  9 Nov Business Development Executive (rejected)
- **thornbury-health** (Thornbury Health) · other_mnc
  28 Jul Project Coordinator (rejected)
- **thornbury-logistics** (Thornbury Logistics) · local_company · flags: silent
  8 Oct Inside Sales Representative (unlikely)
- **thornbury-partners** (Thornbury Partners) · consulting · flags: silent, live
  13 Nov Key Account Manager (going cold)
- **thornbury-retail** (Thornbury Retail) · local_company · flags: silent, live
  10 Nov Customer Success Manager (going cold)
- **underhill-digital** (Underhill Digital) · startup_scaleup · flags: silent
  4 Aug Project Coordinator (unlikely)
- **underhill-health** (Underhill Health) · other_mnc · flags: silent
  6 Jul Account Executive (unlikely)
- **underhill-partners** (Underhill Partners) · consulting · flags: silent
  22 Jul Associate Product Manager (unlikely)
- **underhill-payments** (Underhill Payments) · startup_scaleup · flags: live
  21 Nov Partnerships Executive (new)
- **underhill-retail** (Underhill Retail) · local_company · flags: silent, live
  31 Oct Partnerships Executive (going cold)
- **underhill-software** (Underhill Software) · tech_mnc · flags: silent
  6 Aug Revenue Operations Analyst (unlikely)
- **vantage-point-digital** (Vantage Point Digital) · startup_scaleup · flags: silent
  12 Oct Partnerships Executive (unlikely)
- **vantage-point-health** (Vantage Point Health) · other_mnc · flags: live
  21 Nov Revenue Operations Analyst (new)
- **vantage-point-logistics** (Vantage Point Logistics) · local_company
  20 Aug Account Executive (rejected)
- **vantage-point-retail** (Vantage Point Retail) · local_company · flags: silent
  23 Jul Product Operations Specialist (unlikely)
- **vantage-point-systems** (Vantage Point Systems) · tech_mnc · flags: silent, live
  19 Oct Supply Chain Coordinator (going cold)
- **wexcombe-foods** (Wexcombe Foods) · other_mnc · flags: silent
  17 Jul Key Account Manager (unlikely)
- **wexcombe-partners** (Wexcombe Partners) · consulting · flags: live
  27 Nov Key Account Manager (new)
- **wexcombe-systems** (Wexcombe Systems) · tech_mnc · flags: silent
  17 Oct PMO Analyst (unlikely)
- **wren-systems** (Wren Systems) · startup_scaleup · flags: live
  26 Oct Implementation Consultant (IN TALKS)
- **yarrowby-health** (Yarrowby Health) · other_mnc
  17 Jun Product Operations Specialist (rejected)
- **yarrowby-logistics** (Yarrowby Logistics) · local_company · flags: silent, live
  20 Oct Inside Sales Representative (going cold)
- **yarrowby-payments** (Yarrowby Payments) · startup_scaleup · flags: rejected ≤30d (clears 2 Dec)
  26 Oct Supply Chain Coordinator (rejected)
- **yarrowby-retail** (Yarrowby Retail) · local_company · flags: silent
  26 Aug Business Analyst (unlikely)
- **yarrowby-systems** (Yarrowby Systems) · tech_mnc
  8 Jul Partnerships Executive (rejected)
<!-- /gen:digest -->

## What happened to each month's applications (cohort view)

Each row follows the applications **sent in that month** to the as-of date. **Got a reply** = any response at all, including automated rejections. **Reached interview** = at least one interview logged. **Days to first reply** = median days from applying to the first response of any kind. The *By week* table counts responses in the week they *arrived*, so its monthly totals differ.

<!-- gen:cohort -->
| Applied in | Sent | Got a reply | Reached interview | Days to first reply | Where they stand now |
|---|---|---|---|---|---|
| Dec | 1 | 0 (0%) | 0 (0%) | — | Alive 1 |
| Nov | 27 | 5 (19%) | 1 (4%) | 10 | IN TALKS 2, Alive 22, Rejected 3 |
| Oct | 26 | 4 (15%) | 0 (0%) | 12 | IN TALKS 1, Alive 8, Unlikely 14, Rejected 3 |
| Sep | 33 | 12 (36%) | 4 (12%) | 10 | Unlikely 23, Rejected 10 |
| Aug | 25 | 8 (32%) | 4 (16%) | 12 | Unlikely 18, Rejected 7 |
| Jul | 29 | 10 (34%) | 5 (17%) | 13 | Unlikely 22, Rejected 6, Hiring closed 1 |
| Jun | 14 | 6 (43%) | 0 (0%) | 13 | Unlikely 8, Rejected 6 |
| **All** | 155 | 45 (29%) | 14 (9%) | 10 | IN TALKS 3, Alive 31, Unlikely 85, Rejected 35, Hiring closed 1 |
<!-- /gen:cohort -->

## Patterns (computed)

<!-- gen:patterns -->
Computed by the script from the rows, never hand-edited. Denominator = **matured** applications (applied at least 14 days before 2026-12-01, plus undated ones): 143 of 155. **Any reply** includes automated rejections; **positive** = an interview logged or the role is In talks. Small n: read as signals, not proof. **Direct and referral applications are always read separately**: a referral reaches a person, a direct application usually an ATS screen, so mixing them misstates how a company or segment responds.

Overall (matured · any reply · positive): **direct** 136 · 43 (32%) · 15 (11%); **referral** 7 · 2 (29%) · 1 (14%); all 143 · 45 (31%) · 16 (11%).

| Dimension | Segment | Direct: matured | Direct: any reply | Direct: positive | Referral: matured | Referral: any reply | Referral: positive |
|---|---|---|---|---|---|---|---|
| Track | Sales | 60 | 19 (32%) | 5 (8%) | 4 | 2 (50%) | 1 (25%) |
| Track | Project / Product | 39 | 13 (33%) | 5 (13%) | 1 | 0 (0%) | 0 (0%) |
| Track | Operations | 33 | 10 (30%) | 5 (15%) | 1 | 0 (0%) | 0 (0%) |
| Track | Traineeship | 4 | 1 (25%) | 0 (0%) | 1 | 0 (0%) | 0 (0%) |
| Company type | startup_scaleup | 35 | 14 (40%) | 5 (14%) | 1 | 0 (0%) | 0 (0%) |
| Company type | other_mnc | 31 | 6 (19%) | 1 (3%) | 1 | 0 (0%) | 0 (0%) |
| Company type | tech_mnc | 23 | 8 (35%) | 3 (13%) | 2 | 2 (100%) | 1 (50%) |
| Company type | local_company | 21 | 4 (19%) | 1 (5%) | 2 | 0 (0%) | 0 (0%) |
| Company type | consulting | 19 | 6 (32%) | 2 (11%) |  |  |  |
| Company type | big_tech | 6 | 4 (67%) | 2 (33%) | 1 | 0 (0%) | 0 (0%) |
| Company type | government | 1 | 1 (100%) | 1 (100%) |  |  |  |
| Channel | company_site (inferred) | 63 | 22 (35%) | 7 (11%) | 6 | 1 (17%) | 1 (17%) |
| Channel | linkedin | 52 | 13 (25%) | 6 (12%) | 1 | 1 (100%) | 0 (0%) |
| Channel | email | 11 | 6 (55%) | 0 (0%) |  |  |  |
| Channel | recruiter | 9 | 1 (11%) | 1 (11%) |  |  |  |
| Channel | direct_to_hr | 1 | 1 (100%) | 1 (100%) |  |  |  |
| Referral kind | direct | 136 | 43 (32%) | 15 (11%) |  |  |  |
| Referral kind | referral: employee |  |  |  | 4 | 2 (50%) | 1 (25%) |
| Referral kind | referral: link |  |  |  | 3 | 0 (0%) | 0 (0%) |
| Roles sent to that company that day | 1 | 134 | 42 (31%) | 15 (11%) | 7 | 2 (29%) | 1 (14%) |
| Roles sent to that company that day | 2-3 | 2 | 1 (50%) | 0 (0%) |  |  |  |
| Data in the title | no | 136 | 43 (32%) | 15 (11%) | 7 | 2 (29%) | 1 (14%) |
| Level (title heuristic) | junior | 98 | 29 (30%) | 8 (8%) | 3 | 1 (33%) | 1 (33%) |
| Level (title heuristic) | mid | 33 | 12 (36%) | 6 (18%) | 3 | 1 (33%) | 0 (0%) |
| Level (title heuristic) | trainee | 4 | 1 (25%) | 0 (0%) | 1 | 0 (0%) | 0 (0%) |
| Level (title heuristic) | unclear | 1 | 1 (100%) | 1 (100%) |  |  |  |
| Priority group (hint) | 1 | 99 | 32 (32%) | 10 (10%) | 5 | 2 (40%) | 1 (20%) |
| Priority group (hint) | 2 | 25 | 6 (24%) | 3 (12%) | 1 | 0 (0%) | 0 (0%) |
| Priority group (hint) | outside | 12 | 5 (42%) | 2 (17%) | 1 | 0 (0%) | 0 (0%) |
| Target (groups 1–2) vs rest | groups 1–2 | 124 | 38 (31%) | 13 (10%) | 6 | 2 (33%) | 1 (17%) |
| Target (groups 1–2) vs rest | rest | 12 | 5 (42%) | 2 (17%) | 1 | 0 (0%) | 0 (0%) |
| Brightlane | Brightlane | 3 | 2 (67%) | 1 (33%) |  |  |  |
| Brightlane | all others | 133 | 41 (31%) | 14 (11%) | 7 | 2 (29%) | 1 (14%) |
| Track, excl. Brightlane | Sales | 58 | 17 (29%) | 4 (7%) | 4 | 2 (50%) | 1 (25%) |
| Track, excl. Brightlane | Project / Product | 39 | 13 (33%) | 5 (13%) | 1 | 0 (0%) | 0 (0%) |
| Track, excl. Brightlane | Operations | 32 | 10 (31%) | 5 (16%) | 1 | 0 (0%) | 0 (0%) |
| Track, excl. Brightlane | Traineeship | 4 | 1 (25%) | 0 (0%) | 1 | 0 (0%) | 0 (0%) |
| Company type, excl. Brightlane | startup_scaleup | 35 | 14 (40%) | 5 (14%) | 1 | 0 (0%) | 0 (0%) |
| Company type, excl. Brightlane | other_mnc | 31 | 6 (19%) | 1 (3%) | 1 | 0 (0%) | 0 (0%) |
| Company type, excl. Brightlane | tech_mnc | 23 | 8 (35%) | 3 (13%) | 2 | 2 (100%) | 1 (50%) |
| Company type, excl. Brightlane | local_company | 21 | 4 (19%) | 1 (5%) | 2 | 0 (0%) | 0 (0%) |
| Company type, excl. Brightlane | consulting | 19 | 6 (32%) | 2 (11%) |  |  |  |
| Company type, excl. Brightlane | big_tech | 3 | 2 (67%) | 1 (33%) | 1 | 0 (0%) | 0 (0%) |
| Company type, excl. Brightlane | government | 1 | 1 (100%) | 1 (100%) |  |  |  |

Confounds (read before quoting a segment): most channels are inferred from company-ATS receipts; title flags, priority group and level are title heuristics.

First-reply timing (45 dated first replies): 0 within 3d, 10 within 7d, 28 within 14d, 43 within 30d, 2 after 30d.
<!-- /gen:patterns -->

## Timelines (roles with logged steps, newest first)

<!-- gen:timelines -->
- **Rydo** — Strategy and Operations Associate. Applied 16 Nov. 24 Nov: Recruiter screen booked.
- **Payvane** — Operations Analyst. Applied 2 Nov. 12 Nov: Asked for a work sample → 19 Nov: Hiring manager interview.
- **Wren Systems** — Implementation Consultant. Applied 26 Oct. 3 Nov: Asked for availability.
- **Orbitly** — Trust and Safety Operations Specialist. Applied 21 Sep. 6 Oct: Not shortlisted.
- **Blackthorn Health** — Implementation Specialist. Applied 16 Sep. 22 Sep: Recruiter call → 2 Oct: First interview → 17 Oct: Not moving forward.
- **Lindqvist Systems** — Key Account Manager. Applied 16 Sep. 26 Sep: Recruiter call → 1 Oct: First interview → 18 Oct: Not moving forward.
- **Fallowfield Systems** — Supply Chain Coordinator. Applied 3 Sep. 8 Sep: Asked for availability → 22 Sep: First interview.
- **Eastmere Analytics** — Supply Chain Coordinator. Applied 1 Sep. 6 Sep: Asked for availability → 22 Sep: First interview.
- **Marlowe Retail** — Key Account Manager. Applied 26 Aug. 31 Aug: Recruiter call → 10 Sep: First interview → 26 Sep: Not moving forward.
- **Heronsgate Digital** — Associate Product Manager. Applied 17 Aug. 27 Aug: Recruiter call → 6 Sep: First interview → 22 Sep: Not moving forward.
- **Lumen & Co** — Client Partner. Applied 17 Aug. 25 Aug: Case interview → 12 Sep: Rejected after case round.
- **Civic Digital Office** — Digital Services Officer. Applied 3 Aug. 2 Oct: First interview.
- **Pennant Digital** — Account Executive. Applied 30 Jul. 6 Aug: Recruiter call → 16 Aug: First interview → 8 Sep: Not moving forward.
- **Fernway** — Product Operations Specialist. Applied 20 Jul. 1 Sep: Requisition cancelled.
- **Brightlane** — Account Manager, SMB. Applied 14 Jul. 28 Jul: Recruiter screen booked → 5 Aug: Hiring manager interview.
- **Netherby Digital** — Customer Operations Specialist. Applied 14 Jul. 25 Jul: Asked for availability → 3 Aug: First interview.
- **Bramwell Partners** — Project Coordinator. Applied 13 Jul. 23 Jul: Recruiter call → 28 Jul: First interview → 10 Aug: Not moving forward.
- **Tessera Cloud** — Sales Development Representative (referral). Applied 9 Jul. 15 Jul: Recruiter call → 29 Jul: Panel interview → 24 Nov: Waiting on final round dates.
- **Kitewell** — Business Operations Associate. Applied 22 Jun. 10 Jul: Position filled.
- **Brightlane** — Partnerships Manager. Applied 8 Jun. 30 Jun: Not moving forward.
<!-- /gen:timelines -->

## Full tracker (newest first)

One row per role. Days = apply→response for rejected/closed, otherwise days waiting as of the as-of date. Ref = referral. Int. = interviews logged. Field-level detail (channel, company type, exact times) is in `applications.csv`.

<!-- gen:table -->
| Company | Role | Applied | First reply | Int. | Outcome | Days | Status | Track | Ref | Note |
|---|---|---|---|---|---|---|---|---|---|---|
| Blackthorn Software | Operations Executive | 1 Dec |  |  | new · countdown from 15 Dec | 0d waiting | Alive | Operations | Yes |  |
| Wexcombe Partners | Key Account Manager | 27 Nov |  |  | new · countdown from 11 Dec | 4d waiting | Alive | Sales |  |  |
| Tessera Cloud | Solutions Consultant | 25 Nov |  |  | new · countdown from 9 Dec | 6d waiting | Alive | Sales |  |  |
| Sablewood Foods | Operations Analyst | 23 Nov |  |  | new · countdown from 7 Dec | 8d waiting | Alive | Operations |  |  |
| Netherby Analytics | Revenue Operations Analyst | 23 Nov |  |  | new · countdown from 7 Dec | 8d waiting | Alive | Operations |  |  |
| Glasshouse Studio | Project Coordinator | 23 Nov |  |  | new · countdown from 7 Dec | 8d waiting | Alive | Project / Product |  |  |
| Vantage Point Health | Revenue Operations Analyst | 21 Nov |  |  | new · countdown from 5 Dec | 10d waiting | Alive | Operations |  |  |
| Underhill Payments | Partnerships Executive | 21 Nov |  |  | new · countdown from 5 Dec | 10d waiting | Alive | Sales |  |  |
| Kingsmead Logistics | Partnerships Executive | 20 Nov |  |  | new · countdown from 4 Dec | 11d waiting | Alive | Sales |  |  |
| Brightlane | Program Manager | 20 Nov |  |  | new · countdown from 4 Dec | 11d waiting | Alive | Project / Product |  |  |
| Juniper Row Payments | Business Development Executive | 18 Nov |  |  | new · countdown from 2 Dec | 13d waiting | Alive | Sales |  |  |
| Greystoke Software | Operations Executive | 18 Nov |  |  | new · countdown from 2 Dec | 13d waiting | Alive | Operations |  |  |
| Rydo | Strategy and Operations Associate | 16 Nov | 24 Nov |  | in conversation · unlikely from 24 Dec | day 7 of 30 | IN TALKS | Operations |  |  |
| Thornbury Partners | Key Account Manager | 13 Nov |  |  | cold 28 Dec | 18d waiting | Alive | Sales |  |  |
| Glenmoor Foods | Key Account Manager | 13 Nov |  |  | cold 13 Dec | 18d waiting | Alive | Sales | Yes |  |
| Alderpoint Systems | Implementation Specialist | 13 Nov |  |  | cold 28 Dec | 18d waiting | Alive | Project / Product |  |  |
| Netherby Software | Account Executive | 12 Nov | 21 Nov |  | 21 Nov | 9d | Rejected | Sales |  |  |
| Thornbury Retail | Customer Success Manager | 10 Nov |  |  | cold 25 Dec | 21d waiting | Alive | Sales |  |  |
| Foxglove Retail | Operations Executive | 10 Nov |  |  | cold 10 Dec | 21d waiting | Alive | Operations | Yes |  |
| Thornbury Foods | Business Development Executive | 9 Nov | 22 Nov |  | 22 Nov | 13d | Rejected | Sales |  |  |
| Rosemoor Payments | Project Coordinator | 9 Nov |  |  | cold 24 Dec | 22d waiting | Alive | Project / Product |  |  |
| Harbor Distribution | Key Account Executive | 9 Nov |  |  | cold 24 Dec | 22d waiting | Alive | Sales |  |  |
| Elmstead Systems | Business Analyst | 6 Nov |  |  | cold 21 Dec | 25d waiting | Alive | Project / Product |  |  |
| Bramwell Analytics | Business Operations Associate | 6 Nov |  |  | cold 21 Dec | 25d waiting | Alive | Operations |  |  |
| Inchbrook Partners | Graduate Trainee, Commercial | 4 Nov | 29 Nov |  | 29 Nov | 25d | Rejected | Traineeship |  |  |
| Copperleaf Health | PMO Analyst | 3 Nov |  |  | cold 18 Dec | 28d waiting | Alive | Project / Product |  |  |
| Payvane | Operations Analyst | 2 Nov | 12 Nov | 1 | in conversation · unlikely from 19 Dec | day 12 of 30 | IN TALKS | Operations |  |  |
| Bramwell Digital | Partnerships Executive | 2 Nov |  |  | cold 17 Dec | 29d waiting | Alive | Sales |  |  |
| Underhill Retail | Partnerships Executive | 31 Oct |  |  | cold 15 Dec | 31d waiting | Alive | Sales |  |  |
| Cinderhill Partners | Project Coordinator | 30 Oct |  |  | cold 14 Dec | 32d waiting | Alive | Project / Product |  |  |
| Pennant Health | Key Account Manager | 27 Oct |  |  | cold 11 Dec | 35d waiting | Alive | Sales |  |  |
| Eastmere Retail | Business Development Executive | 27 Oct |  |  | cold 11 Dec | 35d waiting | Alive | Sales |  |  |
| Yarrowby Payments | Supply Chain Coordinator | 26 Oct | 1 Nov |  | 1 Nov | 6d | Rejected | Operations |  |  |
| Wren Systems | Implementation Consultant | 26 Oct | 3 Nov |  | in conversation · unlikely from 3 Dec | day 28 of 30 | IN TALKS | Project / Product |  |  |
| Dovecote Foods | PMO Analyst | 26 Oct |  |  | cold 10 Dec | 36d waiting | Alive | Project / Product |  |  |
| Ashcombe Partners | Inside Sales Representative | 22 Oct | 7 Nov |  | 7 Nov | 16d | Rejected | Sales |  |  |
| Yarrowby Logistics | Inside Sales Representative | 20 Oct |  |  | cold 4 Dec | 42d waiting | Alive | Sales |  |  |
| Vantage Point Systems | Supply Chain Coordinator | 19 Oct |  |  | cold 3 Dec | 43d waiting | Alive | Operations |  |  |
| Sablewood Payments | Inside Sales Representative | 19 Oct | 4 Nov |  | 4 Nov | 16d | Rejected | Sales |  |  |
| Kestrel | Ads Sales Specialist | 19 Oct |  |  | cold 3 Dec | 43d waiting | Alive | Sales |  |  |
| Wexcombe Systems | PMO Analyst | 17 Oct |  |  | no reply | 45d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Juniper Row Payments | Product Operations Specialist | 15 Oct |  |  | no reply | 47d silent | Unlikely (30d+ silent) | Project / Product | Yes |  |
| Ashcombe Logistics | PMO Analyst | 15 Oct |  |  | no reply | 47d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Cinderhill Health | Key Account Manager | 13 Oct |  |  | no reply | 49d silent | Unlikely (45d+ silent) | Sales |  |  |
| Vantage Point Digital | Partnerships Executive | 12 Oct |  |  | no reply | 50d silent | Unlikely (45d+ silent) | Sales |  |  |
| Rosemoor Health | Customer Success Manager | 12 Oct |  |  | no reply | 50d silent | Unlikely (45d+ silent) | Sales |  |  |
| Pennant Logistics | Management Associate Programme | 12 Oct |  |  | no reply | 50d silent | Unlikely (30d+ silent) | Traineeship | Yes |  |
| Meridian Bank | Graduate Associate Programme | 12 Oct |  |  | no reply | 50d silent | Unlikely (45d+ silent) | Traineeship |  |  |
| Lindqvist Systems | PMO Analyst | 9 Oct |  |  | no reply | 53d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Thornbury Logistics | Inside Sales Representative | 8 Oct |  |  | no reply | 54d silent | Unlikely (45d+ silent) | Sales |  |  |
| Kingsmead Systems | Inside Sales Representative | 8 Oct |  |  | no reply | 54d silent | Unlikely (45d+ silent) | Sales |  |  |
| Orbitly | Account Executive | 5 Oct |  |  | no reply | 57d silent | Unlikely (30d+ silent) | Sales | Yes |  |
| Lindqvist Systems | Strategy and Operations Analyst | 5 Oct |  |  | no reply | 57d silent | Unlikely (45d+ silent) | Operations |  |  |
| Glenmoor Payments | PMO Analyst | 5 Oct |  |  | no reply | 57d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Hartwell Health | Project Coordinator | 30 Sep | 15 Oct |  | 15 Oct | 15d | Rejected | Project / Product |  |  |
| Alderpoint Foods | Project Coordinator | 30 Sep |  |  | no reply | 62d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Glenmoor Analytics | Business Development Executive | 28 Sep |  |  | no reply | 64d silent | Unlikely (45d+ silent) | Sales |  |  |
| Fallowfield Analytics | Partnerships Executive | 28 Sep | 2 Oct |  | 2 Oct | 4d | Rejected | Sales |  |  |
| Dovecote Analytics | Supply Chain Coordinator | 26 Sep | 21 Oct |  | 21 Oct | 25d | Rejected | Operations |  |  |
| Greystoke Partners | Customer Success Manager | 24 Sep |  |  | no reply | 68d silent | Unlikely (45d+ silent) | Sales |  |  |
| Eastmere Foods | Business Development Executive | 22 Sep |  |  | no reply | 70d silent | Unlikely (45d+ silent) | Sales |  |  |
| Orbitly | Trust and Safety Operations Specialist | 21 Sep | 6 Oct |  | 6 Oct | 15d | Rejected | Operations |  |  |
| Fallowfield Health | Operations Analyst | 21 Sep |  |  | no reply | 71d silent | Unlikely (45d+ silent) | Operations |  |  |
| Elmstead Payments | Product Operations Specialist | 21 Sep |  |  | no reply | 71d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Blackthorn Partners | Operations Analyst | 21 Sep |  |  | no reply | 71d silent | Unlikely (45d+ silent) | Operations |  |  |
| Greystoke Analytics | Strategy and Operations Analyst | 19 Sep |  |  | no reply | 73d silent | Unlikely (45d+ silent) | Operations |  |  |
| Elmstead Analytics | Partnerships Executive | 19 Sep |  |  | no reply | 73d silent | Unlikely (45d+ silent) | Sales |  |  |
| Foxglove Foods | Operations Executive | 18 Sep |  |  | no reply | 74d silent | Unlikely (45d+ silent) | Operations |  |  |
| Driftwood Logistics | Partnerships Executive | 17 Sep |  |  | no reply | 75d silent | Unlikely (45d+ silent) | Sales |  |  |
| Ashcombe Software | Partnerships Executive | 17 Sep |  |  | no reply | 75d silent | Unlikely (45d+ silent) | Sales |  |  |
| Rosemoor Digital | Business Analyst | 16 Sep |  |  | no reply | 76d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Lindqvist Systems | Key Account Manager | 16 Sep | 26 Sep | 1 | 18 Oct | 32d | Rejected | Sales |  |  |
| Blackthorn Health | Implementation Specialist | 16 Sep | 22 Sep | 1 | 17 Oct | 31d | Rejected | Project / Product |  |  |
| Saltmarsh Games | Partnerships Associate | 14 Sep |  |  | no reply | 78d silent | Unlikely (45d+ silent) | Sales |  |  |
| Oakhurst Digital | Inside Sales Representative | 12 Sep | 24 Sep |  | 24 Sep | 12d | Rejected | Sales |  |  |
| Sablewood Analytics | Project Coordinator | 10 Sep | 15 Sep |  | 15 Sep | 5d | Rejected | Project / Product |  |  |
| Cinderhill Systems | Associate Product Manager | 10 Sep |  |  | no reply | 82d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Greystoke Health | Customer Success Manager | 9 Sep | 30 Sep |  | 30 Sep | 21d | Rejected | Sales |  |  |
| Juniper Row Payments | Partnerships Executive | 8 Sep |  |  | no reply | 84d silent | Unlikely (45d+ silent) | Sales |  |  |
| Quayside Health | Operations Coordinator | 7 Sep |  |  | no reply | 85d silent | Unlikely (45d+ silent) | Operations |  |  |
| Netherby Partners | Partnerships Executive | 7 Sep |  |  | no reply | 85d silent | Unlikely (45d+ silent) | Sales |  |  |
| Copperleaf Foods | Project Coordinator | 7 Sep |  |  | no reply | 85d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Hartwell Health | Revenue Operations Analyst | 4 Sep |  |  | no reply | 88d silent | Unlikely (45d+ silent) | Operations |  |  |
| Rosemoor Analytics | Account Executive | 3 Sep | 13 Sep |  | 13 Sep | 10d | Rejected | Sales |  |  |
| Glenmoor Health | Supply Chain Coordinator | 3 Sep |  |  | no reply | 89d silent | Unlikely (45d+ silent) | Operations |  |  |
| Fallowfield Systems | Supply Chain Coordinator | 3 Sep | 8 Sep | 1 | went quiet after 22 Sep | 70d quiet | Unlikely (quiet after a reply) | Operations |  |  |
| Eastmere Analytics | Supply Chain Coordinator | 1 Sep | 6 Sep | 1 | went quiet after 22 Sep | 70d quiet | Unlikely (quiet after a reply) | Operations |  |  |
| Cinderhill Digital | Key Account Manager | 31 Aug |  |  | no reply | 92d silent | Unlikely (45d+ silent) | Sales |  |  |
| Oakhurst Foods | Operations Executive | 29 Aug |  |  | no reply | 94d silent | Unlikely (45d+ silent) | Operations |  |  |
| Quarry Lane Analytics | Customer Operations Specialist | 27 Aug |  |  | no reply | 96d silent | Unlikely (45d+ silent) | Operations |  |  |
| Yarrowby Retail | Business Analyst | 26 Aug |  |  | no reply | 97d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Marlowe Retail | Key Account Manager | 26 Aug | 31 Aug | 1 | 26 Sep | 31d | Rejected | Sales |  |  |
| Greystoke Foods | Account Executive | 25 Aug |  |  | no reply | 98d silent | Unlikely (45d+ silent) | Sales |  |  |
| Cinderhill Software | Account Executive | 25 Aug | 19 Sep |  | 19 Sep | 25d | Rejected | Sales | Yes |  |
| Pinecrest Retail | E-commerce Executive | 24 Aug |  |  | no reply · posting closed without a reply | 99d silent | Unlikely (posting closed, no reply) | Operations |  | Posting closed: listing says no longer accepting applications |
| Vantage Point Logistics | Account Executive | 20 Aug | 29 Aug |  | 29 Aug | 9d | Rejected | Sales |  |  |
| Marlowe Retail | Revenue Operations Analyst | 20 Aug |  |  | no reply | 103d silent | Unlikely (45d+ silent) | Operations |  |  |
| Lumen & Co | Client Partner | 17 Aug | 25 Aug | 1 | 12 Sep | 26d | Rejected | Sales |  |  |
| Inchbrook Partners | Customer Success Manager | 17 Aug |  |  | no reply | 106d silent | Unlikely (45d+ silent) | Sales |  |  |
| Heronsgate Digital | Associate Product Manager | 17 Aug | 27 Aug | 1 | 22 Sep | 36d | Rejected | Project / Product |  |  |
| Hartwell Health | Partnerships Executive | 11 Aug |  |  | no reply | 112d silent | Unlikely (45d+ silent) | Sales |  |  |
| Northwind Pay | Revenue Operations Analyst | 10 Aug |  |  | no reply | 113d silent | Unlikely (45d+ silent) | Operations |  |  |
| Glenmoor Systems | Business Operations Associate | 7 Aug |  |  | no reply | 116d silent | Unlikely (45d+ silent) | Operations |  |  |
| Foxglove Partners | Customer Success Manager | 7 Aug |  |  | no reply | 116d silent | Unlikely (45d+ silent) | Sales |  |  |
| Underhill Software | Revenue Operations Analyst | 6 Aug |  |  | no reply | 117d silent | Unlikely (45d+ silent) | Operations |  |  |
| Inchbrook Partners | Key Account Manager | 5 Aug |  |  | no reply | 118d silent | Unlikely (45d+ silent) | Sales |  |  |
| Underhill Digital | Project Coordinator | 4 Aug |  |  | no reply | 119d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Netherby Payments | PMO Analyst | 4 Aug | 21 Aug |  | 21 Aug | 17d | Rejected | Project / Product |  |  |
| Kingsmead Retail | Revenue Operations Analyst | 3 Aug | 17 Aug |  | 17 Aug | 14d | Rejected | Operations |  |  |
| Hartwell Health | PMO Analyst | 3 Aug |  |  | no reply | 120d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Civic Digital Office | Digital Services Officer | 3 Aug | 2 Oct | 1 | went quiet after 2 Oct | 60d quiet | Unlikely (quiet after a reply) | Project / Product |  |  |
| Rosemoor Partners | PMO Analyst | 1 Aug |  |  | no reply | 122d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Pennant Digital | Account Executive | 30 Jul | 6 Aug | 1 | 8 Sep | 40d | Rejected | Sales |  |  |
| Blackthorn Analytics | Management Associate Programme | 30 Jul |  |  | no reply | 124d silent | Unlikely (45d+ silent) | Traineeship |  |  |
| Thornbury Health | Project Coordinator | 28 Jul | 6 Aug |  | 6 Aug | 9d | Rejected | Project / Product |  |  |
| Juniper Row Payments | Business Analyst | 28 Jul |  |  | no reply | 126d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Blackthorn Payments | Partnerships Executive | 28 Jul |  |  | no reply | 126d silent | Unlikely (45d+ silent) | Sales |  |  |
| Greystoke Logistics | Business Development Executive | 27 Jul |  |  | no reply | 127d silent | Unlikely (45d+ silent) | Sales |  |  |
| Pennant Systems | Product Operations Specialist | 24 Jul |  |  | no reply | 130d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Vantage Point Retail | Product Operations Specialist | 23 Jul |  |  | no reply | 131d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Inchbrook Partners | Business Analyst | 23 Jul | 15 Aug |  | 15 Aug | 23d | Rejected | Project / Product |  |  |
| Underhill Partners | Associate Product Manager | 22 Jul |  |  | no reply | 132d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Bramwell Retail | Management Associate Programme | 22 Jul |  |  | no reply | 132d silent | Unlikely (45d+ silent) | Traineeship |  |  |
| Fernway | Product Operations Specialist | 20 Jul | 1 Sep |  | 1 Sep | 43d | Hiring closed | Project / Product |  | Role closed before review |
| Wexcombe Foods | Key Account Manager | 17 Jul |  |  | no reply | 137d silent | Unlikely (45d+ silent) | Sales |  |  |
| Copperleaf Logistics | Inside Sales Representative | 16 Jul |  |  | no reply | 138d silent | Unlikely (45d+ silent) | Sales |  |  |
| Sablewood Digital | Strategy and Operations Analyst | 15 Jul |  |  | no reply | 139d silent | Unlikely (45d+ silent) | Operations |  |  |
| Elmstead Logistics | Business Analyst | 15 Jul |  |  | no reply | 139d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Netherby Digital | Customer Operations Specialist | 14 Jul | 25 Jul | 1 | went quiet after 3 Aug | 120d quiet | Unlikely (quiet after a reply) | Operations |  |  |
| Brightlane | Account Manager, SMB | 14 Jul | 28 Jul | 1 | went quiet after 5 Aug | 118d quiet | Unlikely (quiet after a reply) | Sales |  |  |
| Fallowfield Partners | Partnerships Executive | 13 Jul |  |  | no reply | 141d silent | Unlikely (45d+ silent) | Sales |  |  |
| Bramwell Partners | Project Coordinator | 13 Jul | 23 Jul | 1 | 10 Aug | 28d | Rejected | Project / Product |  |  |
| Hartwell Health | Supply Chain Coordinator | 11 Jul |  |  | no reply | 143d silent | Unlikely (45d+ silent) | Operations |  |  |
| Elmstead Software | Business Analyst | 10 Jul |  |  | no reply | 144d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Tessera Cloud | Sales Development Representative | 9 Jul | 15 Jul | 1 | went quiet after 29 Jul | 125d quiet | Unlikely (quiet after a reply) | Sales | Yes |  |
| Yarrowby Systems | Partnerships Executive | 8 Jul | 26 Jul |  | 26 Jul | 18d | Rejected | Sales |  |  |
| Quarry Lane Payments | Customer Success Manager | 8 Jul |  |  | no reply | 146d silent | Unlikely (45d+ silent) | Sales |  |  |
| Underhill Health | Account Executive | 6 Jul |  |  | no reply | 148d silent | Unlikely (45d+ silent) | Sales |  |  |
| Elmstead Foods | Inside Sales Representative | 4 Jul |  |  | no reply | 150d silent | Unlikely (45d+ silent) | Sales |  |  |
| Heronsgate Partners | Business Development Executive | 2 Jul | 31 Jul |  | 31 Jul | 29d | Rejected | Sales |  |  |
| Harbourline Logistics | Operations Executive | 2 Jul |  |  | no reply | 152d silent | Unlikely (45d+ silent) | Operations |  |  |
| Inchbrook Partners | Revenue Operations Analyst | 30 Jun |  |  | no reply | 154d silent | Unlikely (45d+ silent) | Operations |  |  |
| Driftwood Foods | Key Account Manager | 29 Jun |  |  | no reply | 155d silent | Unlikely (45d+ silent) | Sales |  |  |
| Eastmere Systems | Key Account Manager | 27 Jun | 5 Jul |  | 5 Jul | 8d | Rejected | Sales |  |  |
| Pennant Foods | Strategy and Operations Analyst | 25 Jun |  |  | no reply | 159d silent | Unlikely (45d+ silent) | Operations |  |  |
| Kitewell | Business Operations Associate | 22 Jun | 10 Jul |  | 10 Jul | 18d | Rejected | Operations |  |  |
| Bramwell Systems | Inside Sales Representative | 20 Jun | 28 Jun |  | 28 Jun | 8d | Rejected | Sales |  |  |
| Yarrowby Health | Product Operations Specialist | 17 Jun | 24 Jun |  | 24 Jun | 7d | Rejected | Project / Product |  |  |
| Quarry Lane Foods | Associate Product Manager | 15 Jun |  |  | no reply | 169d silent | Unlikely (45d+ silent) | Project / Product |  |  |
| Orchard Analytics | Customer Success Manager | 15 Jun |  |  | no reply | 169d silent | Unlikely (45d+ silent) | Sales |  |  |
| Lindqvist Systems | Inside Sales Representative | 8 Jun |  |  | no reply | 176d silent | Unlikely (45d+ silent) | Sales |  |  |
| Brightlane | Partnerships Manager | 8 Jun | 30 Jun |  | 30 Jun | 22d | Rejected | Sales |  |  |
| Brightlane | Merchant Operations Analyst | 8 Jun |  |  | no reply | 176d silent | Unlikely (45d+ silent) | Operations |  |  |
| Dovecote Partners | Key Account Manager | 4 Jun |  |  | no reply | 180d silent | Unlikely (45d+ silent) | Sales |  |  |
| Eastmere Software | PMO Analyst | 2 Jun | 21 Jun |  | 21 Jun | 19d | Rejected | Project / Product |  |  |
<!-- /gen:table -->

## By week

Monday-start weeks, labelled by the month holding the week's Thursday. Responses count in the week they **arrived**; rejections logged with an estimated date (no source date) are left out of this table.

<!-- gen:weeks -->
| Week | Dates | Sent | Reply or interview invite | Rejected | Hiring closed | Sent to |
|---|---|---|---|---|---|---|
| Dec W1 | 30 Nov – 6 Dec | 1 |  |  |  | Blackthorn Software 1 |
| Nov W4 | 23 Nov – 29 Nov | 5 | 1 | 1 |  | Glasshouse Studio 1, Netherby Analytics 1, Sablewood Foods 1, Tessera Cloud 1, Wexcombe Partners 1 |
| Nov W3 | 16 Nov – 22 Nov | 7 |  | 2 |  | Brightlane 1, Greystoke Software 1, Juniper Row Payments 1, Kingsmead Logistics 1, Rydo 1, Underhill Payments 1, Vantage Point Health 1 |
| Nov W2 | 9 Nov – 15 Nov | 9 | 1 |  |  | Alderpoint Systems 1, Foxglove Retail 1, Glenmoor Foods 1, Harbor Distribution 1, Netherby Software 1, Rosemoor Payments 1, Thornbury Foods 1, Thornbury Partners 1, Thornbury Retail 1 |
| Nov W1 | 2 Nov – 8 Nov | 6 | 1 | 2 |  | Bramwell Analytics 1, Bramwell Digital 1, Copperleaf Health 1, Elmstead Systems 1, Inchbrook Partners 1, Payvane 1 |
| Oct W5 | 26 Oct – 1 Nov | 7 |  | 1 |  | Cinderhill Partners 1, Dovecote Foods 1, Eastmere Retail 1, Pennant Health 1, Underhill Retail 1, Wren Systems 1, Yarrowby Payments 1 |
| Oct W4 | 19 Oct – 25 Oct | 5 |  | 1 |  | Ashcombe Partners 1, Kestrel 1, Sablewood Payments 1, Vantage Point Systems 1, Yarrowby Logistics 1 |
| Oct W3 | 12 Oct – 18 Oct | 8 |  | 3 |  | Ashcombe Logistics 1, Cinderhill Health 1, Juniper Row Payments 1, Meridian Bank 1, Pennant Logistics 1, Rosemoor Health 1, Vantage Point Digital 1, Wexcombe Systems 1 |
| Oct W2 | 5 Oct – 11 Oct | 6 |  | 1 |  | Lindqvist Systems 2, Glenmoor Payments 1, Kingsmead Systems 1, Orbitly 1, Thornbury Logistics 1 |
| Oct W1 | 28 Sep – 4 Oct | 4 | 1 | 2 |  | Alderpoint Foods 1, Fallowfield Analytics 1, Glenmoor Analytics 1, Hartwell Health 1 |
| Sep W4 | 21 Sep – 27 Sep | 7 | 2 | 3 |  | Blackthorn Partners 1, Dovecote Analytics 1, Eastmere Foods 1, Elmstead Payments 1, Fallowfield Health 1, Greystoke Partners 1, Orbitly 1 |
| Sep W3 | 14 Sep – 20 Sep | 9 |  | 2 |  | Ashcombe Software 1, Blackthorn Health 1, Driftwood Logistics 1, Elmstead Analytics 1, Foxglove Foods 1, Greystoke Analytics 1, Lindqvist Systems 1, Rosemoor Digital 1, Saltmarsh Games 1 |
| Sep W2 | 7 Sep – 13 Sep | 8 | 1 | 3 |  | Cinderhill Systems 1, Copperleaf Foods 1, Greystoke Health 1, Juniper Row Payments 1, Netherby Partners 1, Oakhurst Digital 1, Quayside Health 1, Sablewood Analytics 1 |
| Sep W1 | 31 Aug – 6 Sep | 6 | 2 |  | 1 | Cinderhill Digital 1, Eastmere Analytics 1, Fallowfield Systems 1, Glenmoor Health 1, Hartwell Health 1, Rosemoor Analytics 1 |
| Aug W4 | 24 Aug – 30 Aug | 7 | 2 | 1 |  | Cinderhill Software 1, Greystoke Foods 1, Marlowe Retail 1, Oakhurst Foods 1, Pinecrest Retail 1, Quarry Lane Analytics 1, Yarrowby Retail 1 |
| Aug W3 | 17 Aug – 23 Aug | 5 |  | 2 |  | Heronsgate Digital 1, Inchbrook Partners 1, Lumen & Co 1, Marlowe Retail 1, Vantage Point Logistics 1 |
| Aug W2 | 10 Aug – 16 Aug | 2 |  | 2 |  | Hartwell Health 1, Northwind Pay 1 |
| Aug W1 | 3 Aug – 9 Aug | 9 | 1 | 1 |  | Civic Digital Office 1, Foxglove Partners 1, Glenmoor Systems 1, Hartwell Health 1, Inchbrook Partners 1, Kingsmead Retail 1, Netherby Payments 1, Underhill Digital 1, Underhill Software 1 |
| Jul W5 | 27 Jul – 2 Aug | 7 | 1 | 1 |  | Blackthorn Analytics 1, Blackthorn Payments 1, Greystoke Logistics 1, Juniper Row Payments 1, Pennant Digital 1, Rosemoor Partners 1, Thornbury Health 1 |
| Jul W4 | 20 Jul – 26 Jul | 6 | 2 | 1 |  | Bramwell Retail 1, Fernway 1, Inchbrook Partners 1, Pennant Systems 1, Underhill Partners 1, Vantage Point Retail 1 |
| Jul W3 | 13 Jul – 19 Jul | 8 | 1 |  |  | Bramwell Partners 1, Brightlane 1, Copperleaf Logistics 1, Elmstead Logistics 1, Fallowfield Partners 1, Netherby Digital 1, Sablewood Digital 1, Wexcombe Foods 1 |
| Jul W2 | 6 Jul – 12 Jul | 6 |  | 1 |  | Elmstead Software 1, Hartwell Health 1, Quarry Lane Payments 1, Tessera Cloud 1, Underhill Health 1, Yarrowby Systems 1 |
| Jul W1 | 29 Jun – 5 Jul | 5 |  | 2 |  | Driftwood Foods 1, Elmstead Foods 1, Harbourline Logistics 1, Heronsgate Partners 1, Inchbrook Partners 1 |
| Jun W4 | 22 Jun – 28 Jun | 3 |  | 2 |  | Eastmere Systems 1, Kitewell 1, Pennant Foods 1 |
| Jun W3 | 15 Jun – 21 Jun | 4 |  | 1 |  | Bramwell Systems 1, Orchard Analytics 1, Quarry Lane Foods 1, Yarrowby Health 1 |
| Jun W2 | 8 Jun – 14 Jun | 3 |  |  |  | Brightlane 2, Lindqvist Systems 1 |
| Jun W1 | 1 Jun – 7 Jun | 2 |  |  |  | Dovecote Partners 1, Eastmere Software 1 |
<!-- /gen:weeks -->

## Caveats (read before drawing conclusions)

<!-- gen:caveats -->
- **Coverage.** Applications are read from the Gmail label "Job applications" from 2026-06-01 on, plus what the owner reports. Mail that never reached the label is missing unless the owner reported it.
- **Replies are mostly rejections.** "Any reply" counts automated rejections; use "positive" for real interest.
- **Portal statuses are not replies.** "Under review" or "screening" on an employer portal does not move a role out of *no reply*; only a message from a person or a decision does.
- **Classifications are the assistant's.** Track, company type, level hint and inferred channel are an AI assistant's reading of the title and company; the owner can correct any of them.
- All data in this folder is fictional and exists to demonstrate the tracker.
<!-- /gen:caveats -->
