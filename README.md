# Supplier red flags

Before signing with a supplier, procurement and risk teams look for warning signs in the company register: a new company, almost no paid-up capital, accounts filed late. This project checks which of those signs were followed by the company closing, by comparing an old copy of Singapore's register (August 2019 to February 2020) with the one of November 2026.

**[Open the app](https://supplier-red-flags.streamlit.app/)**. It goes to sleep after 12 hours without visitors, so you may have to click once to wake it up.

![The app: a street of ten shophouses at night, four of them shut, above the clearest warning sign](docs/app.png)

## Results

<!-- results:start -->
Of 307,517 companies that were live in the old register, 41% had closed by November 2026.

Overdue accounts are the strongest warning. 71% of the companies whose accounts were more than 30 days late closed, against 35% of the others. With the other flags, age and industry held equal they still closed 1.9 times as often, and the next highest is 1.2, for having fewer than two officers, which looks almost as bad at first (66% against 39%).

Most of these closings are not the kind a buyer fears. 96% of the closed companies were struck off the register or about to be, the usual end for a company that no longer trades. Only 0.8% of all companies were wound up by a court or by creditors, and for those the picture changes. Secured debt matters most: with everything else held equal, such companies were wound up 2.3 times as often. Overdue accounts (1.4 times), an earlier name (1.4) and being new (1.2) point the same way. Companies with almost no capital (0.49) or no auditor (0.48) were wound up only half as often.

![Share of companies that closed with and without each red flag](docs/flags.png)

The dots are plain shares. The ratios in the text hold the other flags, age and industry equal, so the two can differ, as they do for new companies.

### Government suppliers

Of 3,845 companies that won a tender, 77 closed afterwards, where their profiles predicted 495. But they were wound up by a court or creditors about as often as similar companies: 39 times, where 34 were expected (ratio 1.15, 95% interval 0.82 to 1.57).

The flags mean something else for them. 17 suppliers without an auditor were wound up, where 7 were expected (ratio 2.5, 95% interval 1.5 to 4.0), although among all companies a missing auditor points the other way. Closings of any kind were more common among suppliers that were new (4.5% against 1.7%), had almost no capital (4.0% against 1.8%) or had no auditor (3.3% against 1.4%). Fewer than two officers shows up too, but only 42 suppliers had that.

### Counting flags or using a model

Adding up red flags, as a checklist does, finds the wrong companies. For closings by a court or creditors it ranks worse than a coin flip, with an AUC of 0.41 (95% interval 0.39 to 0.44). A model on the values behind the flags does better. These are the scores on 88,833 companies it had not seen:

| Ranking by | AUC, any closing | AUC, wound up by a court or creditors | Of those, found in the top 10% |
| --- | --- | --- | --- |
| Number of red flags | 0.64 | 0.41 | 5% |
| Logistic regression on the nine flags | 0.71 | 0.67 | 27% |
| Boosted trees on the underlying values | **0.74** (0.73 to 0.74) | **0.75** (0.73 to 0.77) | **40%** |

Among the suppliers the trees reach 0.61 for any closing (0.55 to 0.68) and 0.71 for forced ones (0.62 to 0.79).

### The score that was too good

data.gov.sg only serves the latest register, so the easy way to build this is to download it once and predict who is no longer live. The same trees then reach an AUC of 0.96. That score means nothing, because today's values were recorded after the companies closed. One column is enough to give it away. A closed company stops filing, so the due date of its next accounts stays in the past. In the 2026 register that date is more than a year old for 91% of the closed companies and 7% of the live ones. With the old register and only the due date taken from 2026, the AUC is already 0.96. With the old values of the same columns it is 0.72.
<!-- results:end -->

## Data

The old register was the hard part. ACRA has since taken paid-up capital and registered charges out of its public file and leaves the auditor almost always empty, and data.gov.sg does not keep old versions. A copy from February 2020 survives in [a public repository](https://github.com/hesamuel/coy_name_matcher). Its files are not equally old: nine of the 27 end in August or September 2019, so every company is measured on the date of its own file.

<!-- data:start -->
- For the letter A the copy was compared with an [official file from January 2021](https://web.archive.org/web/20230327020404/https://storage.data.gov.sg/acra-information-on-corporate-entities/resources/acra-information-on-corporate-entities-a-2021-01-15T00-37-18Z.csv) in the Internet Archive. All 135,222 entities found in both have the same type and registration date.
- The old register has 1,642,845 entities and the one of 30 November 2026 has 2,138,423. None of the old ones is missing in 2026, so no closed company has dropped out of sight.
- GeBIZ names its suppliers but gives no ID. Exact names, current or former, link 5,151 of 6,144 supplier names to the register and cover 95% of the awarded value. The others are mostly foreign companies and people. A matching model was planned for this step and dropped: even a rule that ignores the legal form finds only 32 more names, with 0.02% of the value.
- A wrong link would sometimes point to a company that was registered after it won. For a company picked at random that happens 21% of the time. Among the 5,071 names that fit one company it never happens, so at most about 0.3% of them can be wrong. The 80 names that fit several go to a company that was live in the old register, and the same spelling comes first.
<!-- data:end -->

The checks behind these numbers are in [reports/data_quality.md](reports/data_quality.md).

## Method

- The questions, the nine flags and the rules for choosing a model are in [docs/analysis_plan.md](docs/analysis_plan.md). It was committed before any flag was compared with an outcome, and it says what was added or redone later. Companies whose name starts with A were used to set the thresholds and are left out of every result.
- All flags and model inputs are from the old register, before the first tender in the data (April 2021).
- 30% of the companies are kept for testing. Companies at the same unit stay on the same side, and intervals resample whole units, because related companies often share one.
- The expected number of closings among suppliers comes from a model trained on companies that never won a tender. It turns the chance over the whole period into the chance after the first award with a constant yearly rate. The closings seen in January and December 2021 were close to that rate, and using them instead changes neither conclusion.

## What this cannot show

<!-- limits:start -->
- A closing is not wrongdoing, and many are voluntary. That is why the app shows only register facts for named suppliers, and scores only for a profile you type in.
- The register has no closing dates, so a supplier may have closed long after its contract ended.
- The supplier results rest on 77 closings, 39 of them forced. For forced closings the interval runs from 0.8 to 1.6 times the expected number, so a moderate difference in either direction is still possible.
- The result about auditors is the clearest of 20 comparisons among suppliers. Corrected for that many, p is 0.03. It rests on 17 companies and should be checked again with newer data.
- A company that wins a tender is trading, and many in the register are not. That is the likely reason for the gap between 77 and 495, and it may also make the 34 too low, because a company that does not trade has few creditors. It does not show that tenders keep companies alive.
- The period includes COVID-19, so the rates may not hold for the next seven years.
- The best model needs capital, charges and the auditor, which the public file no longer gives. Without them its AUC for forced closings drops from 0.75 to 0.69.
<!-- limits:end -->

## Running it

Requires Python 3.12 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
make all
make app
```

`make all` runs the tests and recomputes every result from the two tables in `data/`. It needs no internet and takes about two minutes. The tables hold what the analysis uses: the 342,058 companies of the register sample without names or addresses, and the suppliers by name.

`make app` opens the app. It has the nine flags one by one, the test of counting them against picking at random and against the model, a profile to fill in, and a list of the suppliers.

| Step | Command |
| --- | --- |
| Download the registers and awards (1.7 GB) and rebuild the two tables | `make data build` |
| Red flags, one by one | `make flags` |
| Choose the models, then score them on the test companies | `make model` |
| Suppliers against their expected closings | `make suppliers` |
| Write the results into this file | `make report` |

## Licence

The code is under the MIT License. The data has its own licence:

Contains information from ACRA Information on Corporate Entities and Government Procurement via GeBIZ accessed on 22 December 2026 from data.gov.sg which is made available under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence

This project is not affiliated with or endorsed by ACRA, the Ministry of Finance or GeBIZ.
