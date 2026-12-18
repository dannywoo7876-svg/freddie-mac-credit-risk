# Freddie Mac Mortgage Credit Risk: Can Origination Data Pick Out 12-Month Defaults?

## Problem
When Freddie Mac buys a mortgage from a bank, it did not underwrite that loan itself and it carries the loss if the borrower stops paying.
This project asks: **using only information known at origination (credit score, LTV, DTI), how well can we tell which loans will default within their first 12 months?**

- **v1 (this release):** how does the 12-month default rate differ across credit score and LTV bands?
- **v2 (planned):** how well does this information rank loans by risk (scorecard, AUC / Gini, out-of-time test)?

## Data
- Freddie Mac Single-Family Loan-Level Dataset, **sample files** (50,000 loans per year)
  - Origination file: one row per loan (credit score, LTV, DTI, first payment date, ...)
  - Monthly performance file: one row per loan per month, observed up to June 2026
- **Development sample:** 2016, 2017, 2018 (first 12 months of every loan fall before COVID)
- **Out-of-time test sample:** 2022 (kept aside, not used to choose methods)
- The raw data is **not included** in this repository (Freddie Mac terms of use). To reproduce:
  1. Register and sign in at Freddie Mac (Clarity Data Intelligence) and open the SFLLD Data Download page
  2. Download `sample_2016.zip`, `sample_2017.zip`, `sample_2018.zip`, `sample_2022.zip`
  3. Unzip into `data/sample_YYYY/` (e.g. `data/sample_2017/sample_orig_2017.txt`, `sample_perf_2017.txt`)

## Repository structure
| File | Content |
|---|---|
| `freddie_layout.py` | Column names for the two files, not-available codes, and a `load()` helper |
| `notebooks/01_load_and_validate.ipynb` | Steps 1-3: load, explore and validate the 2017 sample |
| `notebooks/02_default_flag_and_rates.ipynb` | Steps 4-7: 12-month default flag, pool 2016-2018, default rate by FICO and LTV |

## Validation findings (2017 sample)
| Check | Result | Action |
|---|---|---|
| Duplicate loans / duplicate loan-months | 0 | none |
| Performance loans missing from origination file | 0 | none |
| FICO not available (9999) | 8 loans | set to NaN, kept as a separate Missing group |
| VantageScore not available | all 50,000 | column not used |
| HARP loans | 1,804 | excluded: DTI not underwritten, LTV can exceed 100% |
| `loan_age` restarts after a loan modification | found in the data | first 12 months defined from `first_payment_date`, not `loan_age` |
| Value ranges after excluding HARP | FICO 572-834, LTV 6-100, DTI 1-50 | within valid ranges (same check passed for 2016 and 2018) |

## Default definition
A loan **defaults (1)** if, in months 0-11 after its first payment date, it is ever **3 or more payments behind (90+ days delinquent)** or shows **RA** (property acquired after foreclosure). A loan that catches up later still counts as a default.

Loans whose first 12 months are not fully visible:

| Case | Flag |
|---|---|
| Records start 13+ months after the first payment | NaN (unknown) |
| Records start 1-11 months after, default seen in the visible months | 1 |
| Records start 1-11 months after, no default seen | NaN (conservative: a default may be in the unseen months) |
| Paid off in full before or during the first 12 months, no default | 0 |

Unknown (NaN) loans are left out of the default-rate denominator.

## Results (development sample 2016-2018)
145,160 loans (HARP excluded), 344 defaults, 12-month default rate about **0.24%**

| Vintage | Loans | Known outcome | Defaults | Default rate |
|---|---|---|---|---|
| 2016 | 47,475 | 45,665 | 63 | 0.14% |
| 2017 | 48,196 | 46,560 | 177 | 0.38% |
| 2018 | 49,489 | 46,981 | 104 | 0.22% |

| FICO band | Default rate | | LTV band | Default rate |
|---|---|---|---|---|
| <620 (n=87) | 0.00% | | <=60 | 0.19% |
| 620-679 | 0.99% | | 60-80 | 0.19% |
| 680-739 | 0.32% | | 80-90 | 0.25% |
| 740+ | 0.11% | | >90 | 0.47% |

- **FICO clearly separates defaults**: the 620-679 band defaults about 9 times as often as the 740+ band.
- **LTV makes a smaller difference**: flat up to 80%, about 2.5 times higher above 90%.

## Limitations
- Defaults are rare (0.24%, 344 loans), so band rates can move a lot with a few loans.
- The <620 band has only 87 loans with a known outcome; its 0% rate cannot be trusted (Freddie Mac buys very few such loans).
- Sample files only (50,000 loans per year), not the full dataset.
- 2016-2018 was a benign credit period; results may not hold in a downturn.
- Bands look at one variable at a time; FICO and LTV are not yet combined.

## Next steps
- Measure ranking power with a single number: AUC, Gini, KS
- WoE / IV binning and a logistic regression scorecard
- Out-of-time test on the 2022 sample, and stability check (PSI)
- Markov roll-rate model: monthly transition matrix (current, 30, 60, 90+, prepaid) -> 12-month default probability compared with the observed rate
- A few validation queries in SQL (DuckDB)

## Tools
Python (pandas, NumPy, Matplotlib), Jupyter

---
AI assistant (Claude) used as a tutor and code reviewer; all analysis code was written and run by me.
