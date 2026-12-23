# Data quality

Sources: an old copy of the ACRA register (August 2019 to February 2020), the register of 30 November 2026, two official files from 2021 for the letter A, and the GeBIZ awards of April 2021 to March 2026. The tables behind every number are in [data_quality_tables.md](data_quality_tables.md), which `make build` rewrites from the raw files.

| # | Check | Result | What follows |
| --- | --- | --- | --- |
| 1 | Size | 1,642,845 entities in the old register, 2,138,423 in the new one, 17,825 award lines that name a supplier | The unit is a local company that was live in the old register. There are 342,058 |
| 2 | Rows per entity | 3,596 rows too many in the old register. A company that changed its name can still have a row under the old one | Keep the row with the most former names |
| 3 | Origin of the old register | A copy, not an official download | Compared with two official files, see below |
| 4 | Entities that disappear | None. Everything in the old register is still in the new one | A company that closed cannot be confused with one that went missing |
| 5 | Companies in the study | 33,370 start with A, 4,700 have no share capital, 25,014 have most of their capital in another currency | Letter A set the thresholds and is left out of the results. No share capital does not count as low capital |
| 6 | Supplier names | 5,114 equal a current name, 37 a former one, 993 none | See below |
| 7 | Impossible links, by registration | 5,071 names fit one company, and none of those companies was registered after its first award | A wrong link would sometimes show up here, so few can be wrong |
| 8 | Columns that change | 83.2% of the companies have another number of officers in 2026, 9.2% another industry | Every flag is taken from the old register |
| 9 | Dates | 18 companies have accounts due after 2022, which cannot be right | Left as they are. They count as not overdue |
| 10 | How common the flags are | From 6.5% (one officer) to 71.6% (no auditor) | Most companies have no auditor, so that flag says little alone |
| 11 | Officers | Live companies older than ten years had 4.0 on average in the old register and 10.6 in 2026 | The column seems to count former officers now, so the two are never compared |
| 12 | How companies closed | 92.4% struck off, 3.3% about to be | Closings by a court or by creditors are counted separately |
| 13 | A looser name rule | 32 more suppliers if the legal form is ignored, with 0.02% of the awarded value | No matching model |
| 14 | Closings over time | Letter A: 5.88% by January 2021 and 13.12% by December 2021. A constant yearly rate gives 6.86% and 13.07% | A constant rate is close enough to work out what to expect after a first award |
| 15 | Auditors | 28.45% of the live companies name one in the old register, and 0.01% in 2026 | Another column that only the old register can provide |
| 16 | Age of the old files | B, C, E, G, O, Q and S end on 1 August 2019, P and W on 1 September 2019, the rest between 6 and 8 February 2020 | Age and overdue accounts are measured on the date of the file a company is in |
| 17 | Impossible links, by status | None of the 4,262 suppliers in the old register that fit one name had closed by then, against 49.7% of all local companies | Hardly any link can be wrong |

## Is the old register genuine?

data.gov.sg keeps no old versions, so the old register comes from a public repository. The Internet Archive has two official files from 2021, both for the letter A. The entity type and the registration date should never change, and they agree for all 135,222 entities found in the January file and all 135,479 in the December file. Names and capital can change, and they drift apart the way real changes would: 99.34% of the names are the same in January and 99.01% in December, and for the paid-up capital of local companies it is 96.89% and 94.97%.

The other letters could not be compared, because no official file of them has survived. Their dates were checked instead, which is how the older files came to light (check 16).

## Suppliers without a link

GeBIZ gives the name of a supplier but no registration number. The 993 names that equal no name in the register hold 4.6% of the awarded value. A random sample of 100 (the first 100 by the MD5 of the cleaned name) has 34 people, 56 foreign companies and institutions, 5 local charities and clubs, one joint venture, and 4 that are unclear.

Check 13 shows what a better matching rule could add. Ignoring the legal form finds 32 more names, and several of those are only namesakes, such as a foreign parent of a local company.
