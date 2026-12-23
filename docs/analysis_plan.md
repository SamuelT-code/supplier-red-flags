# Analysis plan

Written and committed before any red flag was compared with an outcome, except for companies whose name starts with A. Those were used to try out the idea and to choose the thresholds below, so they are left out of every rate and score.

One other thing was known: of the 331 linked suppliers whose name starts with a digit, Q, U, V, X, Y or Z, 11 were no longer live.

## Question

Before signing with a supplier, risk and procurement teams look for warning signs in the company register. Which of those signs, as recorded in February 2020, were followed by the company closing by November 2026? Does the answer hold for companies that won government tenders?

## Data

| Source | Used for |
| --- | --- |
| ACRA register, 8 February 2020 | What could be known about a company beforehand |
| ACRA register, 30 November 2026 | What happened to it |
| GeBIZ awards, April 2021 to March 2026 | Which companies won government tenders |
| ACRA register for letter A, January and December 2021 | Whether the 2020 copy is genuine, and how closings are spread over time |

The dates are the last registration in each file.

## Companies

Local companies that were live in February 2020 and can be found in the 2026 register by their UEN. Sole proprietorships and partnerships are left out: they have no paid-up capital, and their names are often the names of people.

## Outcomes

- **Closed**: struck off, about to be struck off, dissolved, in liquidation, or run by a receiver or judicial manager in 2026.
- **Forced closing**, the more serious part of it: wound up by the court or by creditors, a simplified winding up, or run by a receiver or judicial manager.
- Companies that merged into another one or became a partnership are left out. They did not fail, and they are not comparable with a live company either.

Every status label is assigned to one of these in [status_groups.csv](../sql/status_groups.csv).

## Red flags

All nine use February 2020 values.

| Flag | Definition |
| --- | --- |
| New | Registered less than 3 years earlier |
| Low capital | Paid-up capital of 1,000 or less, in its own currency |
| Overdue accounts | The accounts were due more than 30 days earlier and still not filed |
| One officer | Fewer than two officers on record. A company needs a director and a secretary, and a sole director cannot be both |
| Secured debt | At least one registered charge |
| No auditor | No audit firm on record |
| Shared address | At least 50 live companies at the same unit |
| General trading | Main activity is wholesale trade without a dominant product (SSIC 46900) |
| Renamed | Has had another name before |

For each flag: the share of companies closed with and without it, the difference and the ratio, first as observed and then adjusted for the other flags, age and industry. Intervals are 95% and resample whole addresses, because companies at one address are often related.

## Models

1. The number of flags, which is how a checklist is used.
2. Logistic regression on the nine flags.
3. Gradient boosting on the underlying values: age, capital, charges, officers, days overdue, auditor, companies at the address, industry, company type and earlier names.

- 30% of the companies are the test set. Companies at the same address stay on the same side.
- Companies that won a tender are in neither side. They are a separate test.
- Settings and the choice between models come from cross-validation on the other 70%. A heavier model has to gain at least 0.01 in AUC, otherwise the simpler one stays.
- The test set is opened once. Reported: AUC, calibration, and the share of all closings found when the 10% and 20% with the highest score are checked.

Two more versions of the model show what the data allows. One leaves out the columns that ACRA no longer publishes (capital, charges, auditor). The other uses the December 2026 values of the same companies, which is what a model built from a single download of the register would see.

## Government suppliers

GeBIZ gives the supplier's name but no UEN. A name is linked when it equals the current or a former name in the register, ignoring punctuation and the spelling of "Private Limited". Nothing is linked by similarity. A wrong link can show itself: some would point to a company registered after it won the tender. The share of such impossible links gives an upper limit for the share of wrong ones.

- One row per company, from its first award in the data.
- Every flag is compared again, with Wilson intervals. One is added: a first award of at least 10 times the paid-up capital.
- A supplier was alive when it won, so it cannot be compared with all companies directly. The model gives each supplier's chance of closing over the whole period, and a constant yearly rate turns that into the chance of closing after its first award. The sum over all suppliers is the expected number of closings. Reported: observed divided by expected, with an exact Poisson interval.
- The constant rate is checked with the letter A files from 2021.

## What this cannot show

- A closing is not wrongdoing, and many are voluntary.
- The register gives no closing dates, so a supplier may have closed long after its contract ended.
- The period includes COVID-19. The rates describe these seven years, not the next seven.

## Added after the first results

The first comparison of suppliers counted every closing. It showed 78 closings where 512 were expected, but half of the 78 were forced, against one in fifty among all companies. So the same comparison was made for forced closings alone. It uses a second model, trained on forced closings in the same training companies. Forced closings are rare and the expected number has to be right, so smaller trees were tried and the choice was made on cross-validated log loss.

The split into training and test companies was redone once. The first version depended on the order of a few duplicate rows, so rebuilding the data gave another test set. Now it depends only on the address of a company. The rules for choosing a model stayed the same. The first test set had been scored twice by then, once for all closings and once more when the model for forced closings was added.

A check of the finished work found four mistakes in the data. All results were computed again after fixing them:

- The old register is a copy whose files are not equally old. B, C, E, G, O, Q and S end on 1 August 2019, P and W on 1 September 2019, and the rest between 6 and 8 February 2020. Everything had been measured on 8 February 2020, which called 18,158 companies overdue too early. Now each file has its own date, so "February 2020" above means the date of the file that a company is in.
- Six suppliers were linked to another company with nearly the same name, and five of those had closed or merged before. Now a company that is live in the old register comes first, and then the one with the same spelling.
- "Struck Off (Early Dissolution)" was counted as an ordinary closing. It ends a winding up that has too little money to continue (sections 209 to 211 of the Insolvency, Restructuring and Dissolution Act 2018), so these 91 companies now count as forced closings.
- Some companies have capital in two currencies. The larger amount was kept, but always with the first currency.

The flags and the rules did not change. The models were chosen again from cross-validation, and after that the same test companies were scored a second time. The version with the due date only was added to show which column gives the outcome away.
