# Supplier red flags

Before signing with a supplier, procurement and risk teams look for warning signs in the company register: a new company, almost no paid-up capital, accounts filed late. This project checks which of those signs were followed by the company closing, by comparing Singapore's register of February 2020 with the one of November 2026.

## Results

<!-- results:start -->
Of 307,517 companies that were live in February 2020, 41% had closed by November 2026.

**Overdue accounts are the flag to check first.** 64% of the companies whose accounts were more than 30 days late closed, against 35% of the others. They were also wound up by a court or creditors 1.5 times as often. Companies that were new, had almost no capital, had no auditor or shared their address with many others also closed more often, but only about 1.2 times as often once the other flags, age and industry are held equal. For general wholesalers and renamed companies the same number is 1.05 and 0.98, so those two flags hardly matter for closings in general.

**Counting red flags finds the wrong companies.** 96% of the closed companies were struck off the register, the usual end for a company that no longer trades. Only 0.8% of all companies were wound up by a court or by creditors, and those are the closings a buyer should worry about. For them the number of flags does worse than a coin flip: the AUC is 0.42 (95% interval 0.40 to 0.44). Companies with almost no capital or no auditor were wound up only half as often as the rest (0.49 and 0.46 times), while companies with secured debt closed less often overall (21% against 45%) but were wound up 2.2 times as often.

**Government suppliers close less often, but fail about as often.** Of 3,840 companies that won a tender, 78 closed afterwards, where their profiles predicted 512. But they were wound up by a court or creditors about as often as similar companies: 39 times, where 34 were expected (ratio 1.14, 95% interval 0.81 to 1.56).

**For suppliers, other flags matter.** Among them late accounts made no clear difference (2.8% closed, against 1.9% of the others). Closings were more common among suppliers that were new (4.9% against 1.7%), had almost no capital (4.3% against 1.8%) or had no auditor (3.3% against 1.4%). Suppliers without an auditor were also wound up more often than similar companies: 17 times, where 7 were expected (ratio 2.6, 95% interval 1.5 to 4.2). Among all companies a missing auditor points the other way.

![Share of companies that closed with and without each red flag](docs/flags.png)

A model on the values behind the flags does better than the checklist. These are the scores on 88,835 companies it had not seen:

| Ranking by | AUC, any closing | AUC, wound up by a court or creditors | Of those, found in the top 10% |
| --- | --- | --- | --- |
| Number of red flags | 0.64 | 0.42 | 5% |
| Logistic regression on the nine flags | 0.70 | 0.67 | 27% |
| Boosted trees on the underlying values | **0.74** (0.73 to 0.74) | **0.75** (0.73 to 0.77) | **39%** |

### The score that was too good

data.gov.sg only serves the latest register, so the easy way to build this is to download it once and predict who is no longer live. The same trees then reach an AUC of 0.97. That score is an illusion, because today's values were recorded after the companies closed. The number of officers shows it best. In 2020 a live company older than ten years had 4.0 on average, in 2026 it has 10.6: the column now seems to count everyone who ever held a post, so companies that survive collect more names. With the 2020 values of the same columns the AUC is 0.72.
<!-- results:end -->

## Data

The February 2020 register was the hard part. ACRA has since taken paid-up capital and registered charges out of its public file and leaves the auditor almost always empty, and data.gov.sg does not keep old versions. A copy of the 2020 release survives in [a public repository](https://github.com/hesamuel/coy_name_matcher).

<!-- data:start -->
- For the letter A the copy of 2020 was compared with an [official file from January 2021](https://web.archive.org/web/20230327020404/https://storage.data.gov.sg/acra-information-on-corporate-entities/resources/acra-information-on-corporate-entities-a-2021-01-15T00-37-18Z.csv) in the Internet Archive. All 135,222 entities found in both have the same type and registration date.
- The register of 8 February 2020 has 1,642,845 entities and the one of 30 November 2026 has 2,138,423. None of the 2020 entities is missing in 2026, so no closed company has dropped out of sight.
- GeBIZ names its suppliers but gives no ID. Exact names, current or former, link 5,151 of 6,144 supplier names to the register and cover 95% of the awarded value. The others are mostly foreign companies and people. A matching model was planned for this step and dropped: even a rule that ignores the legal form finds only 32 more names, with 0.02% of the value.
- A wrong link would sometimes point to a company that was registered after it won. For a company picked at random that happens 21% of the time. Among the 5,071 links with a single candidate it never happens, so at most about 0.3% of them can be wrong.
<!-- data:end -->

The checks behind these numbers are in [reports/data_quality.md](reports/data_quality.md).

## Method

- The questions, the nine flags and the rules for choosing a model are in [docs/analysis_plan.md](docs/analysis_plan.md). It was committed before any flag was compared with an outcome, and it says what was added or redone later. Companies whose name starts with A were used to set the thresholds and are left out of every result.
- All flags and model inputs are from February 2020, before the first tender in the data (April 2021).
- 30% of the companies are kept for testing. Companies at the same address stay on the same side, and intervals resample whole addresses, because related companies often share one.
- The expected number of closings among suppliers comes from a model trained on companies that never won a tender. It turns the chance over the whole period into the chance after the first award with a constant yearly rate. The closings seen in January and December 2021 were close to that rate, and using them instead changes neither conclusion.

## What this cannot show

<!-- limits:start -->
- A closing is not wrongdoing, and many are voluntary. That is why the app shows only register facts for named suppliers, and scores only for a profile you type in.
- The register has no closing dates, so a supplier may have closed long after its contract ended.
- The supplier results rest on 78 closings, 39 of them forced. For forced closings the interval runs from 0.8 to 1.6 times the expected number, so a moderate difference in either direction is still possible.
- A company that wins a tender is trading, and many in the register are not. That is the likely reason for the gap between 78 and 512. It does not show that tenders keep companies alive.
- The period includes COVID-19, so the rates may not hold for the next seven years.
- The best model needs capital, charges and the auditor, which the public file no longer has. Without them its AUC for forced closings drops from 0.75 to 0.68.
<!-- limits:end -->

## Running it

Requires Python 3.12 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
make all
make app
```

`make all` runs the tests and recomputes every result from the two tables in `data/`. It needs no internet and takes about two minutes. The tables hold what the analysis uses, without names or addresses for the 342,058 companies in the register sample.

| Step | Command |
| --- | --- |
| Download the registers and awards (1.6 GB) and rebuild the two tables | `make data build` |
| Red flags, one by one | `make flags` |
| Choose the models, then score them on the test companies | `make model` |
| Suppliers against their expected closings | `make suppliers` |
| Write the results into this file | `make report` |

## Licence

The code is under the MIT License. The data has its own licence:

Contains information from ACRA Information on Corporate Entities and Government Procurement via GeBIZ accessed on 22 December 2026 from data.gov.sg which is made available under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence

This project is not affiliated with or endorsed by ACRA, the Ministry of Finance or GeBIZ.
