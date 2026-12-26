# Can origination data pick out 12-month mortgage defaults?

**Short answer: it ranks risk well, but it cannot pick out individual defaults.**

- Trained on 2016-2018 loans and tested on 2022, a model with credit score, LTV and DTI reaches an **AUC of 0.77**.
- The riskiest 10% of 2022 loans contain **40% of the defaults**, but about 97% of the loans in that group did not default.
- **FICO does most of the work** (0.76 on its own). LTV added nothing on its own in 2022 (0.51, the same as chance).
- The model kept the order of risk but not the level: it expected 0.27% of 2022 loans to default and 0.69% did.

![AUC by variable, development and 2022](results/ranking_power.png)

## Problem
When Freddie Mac buys a mortgage from a bank, it did not underwrite that loan itself and it carries the loss if the borrower stops paying.
This project asks: **using only information known at origination (credit score, LTV, DTI), how well can we tell which loans will default within their first 12 months?**

## Data
- Freddie Mac Single-Family Loan-Level Dataset, **sample files** (50,000 loans per year)
  - Origination file: one row per loan (credit score, LTV, DTI, first payment date, ...)
  - Monthly performance file: one row per loan per month, observed up to June 2026
- **Development sample:** 2016, 2017, 2018 (the first 12 months of almost every loan fall before COVID)
- **Out-of-time test sample:** 2022 (kept aside, not used to choose methods)
- The raw data is **not included** in this repository (Freddie Mac terms of use). To reproduce:
  1. Register and sign in at Freddie Mac (Clarity Data Intelligence) and open the SFLLD Data Download page
  2. Download `sample_2016.zip`, `sample_2017.zip`, `sample_2018.zip`, `sample_2022.zip`
  3. Unzip into `data/sample_YYYY/` (e.g. `data/sample_2017/sample_orig_2017.txt`, `sample_perf_2017.txt`), or keep the files anywhere and pass that folder with `--data-dir`

## How to run
```
git clone https://github.com/dannywoo7876-svg/freddie-mac-credit-risk.git
cd freddie-mac-credit-risk
pip install -r requirements.txt
```

**Dashboard** (uses the saved results, so no data download is needed):
```
streamlit run app.py
```

**Full analysis** (needs the sample files):
```
python run.py --data-dir path/to/data
```
Other vintages work the same way, e.g. `python run.py --dev 2017 2018 --test 2022`. To run the notebooks with data outside the repository, set `FREDDIE_DATA_DIR` to that folder.

## Repository structure
| File | Content |
|---|---|
| `run.py` | Runs everything and saves tables and charts to `results/` |
| `app.py` | Streamlit dashboard on the saved results |
| `config.py` | Years, bands and data location |
| `freddie_layout.py` | Column names, not-available codes and file loading |
| `pipeline.py` | Raw files to one row per loan with a 12-month default flag |
| `validate.py` | The same data checks for every vintage |
| `evaluate.py` | Default rates by band, model, AUC / Gini / KS |
| `plots.py` | Charts |
| `notebooks/01`-`03` | The analysis step by step, with outputs |

## Validation findings (2017 sample)
The checks for all four vintages are in [`results/validation.csv`](results/validation.csv).

| Check | Result | Action |
|---|---|---|
| Duplicate loans / duplicate loan-months | 0 | none |
| Performance loans missing from origination file | 0 | none |
| FICO not available (9999) | 8 loans | set to NaN, kept as a separate Missing group |
| VantageScore not available | all 50,000 | column not used |
| HARP loans | 1,804 | excluded: DTI not underwritten, LTV can exceed 100% |
| `loan_age` restarts after a loan modification | found in the data | first 12 months defined from `first_payment_date`, not `loan_age` |
| Value ranges after excluding HARP | FICO 572-834, LTV 6-100, DTI 1-50 | within valid ranges |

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

## Results
| Sample | Loans | Known outcome | Defaults | Default rate |
|---|---|---|---|---|
| 2016 | 47,475 | 45,665 | 63 | 0.14% |
| 2017 | 48,196 | 46,560 | 177 | 0.38% |
| 2018 | 49,489 | 46,981 | 104 | 0.22% |
| **2016-2018 (development)** | 145,160 | 139,206 | 344 | 0.25% |
| **2022 (out-of-time test)** | 50,000 | 49,432 | 340 | 0.69% |

![Default rate by FICO, LTV and DTI band](results/default_rates.png)

Bands with fewer than 100 loans (FICO below 620, Missing) are in [`results/default_rates.csv`](results/default_rates.csv) but not in the chart.

| Ranking power | AUC 2016-2018 | AUC 2022 | Gini 2022 | KS 2022 |
|---|---|---|---|---|
| FICO + LTV + DTI model | 0.76 | 0.77 | 0.53 | 0.43 |
| FICO | 0.73 | 0.76 | 0.52 | 0.39 |
| LTV | 0.60 | 0.51 | 0.02 | 0.05 |
| DTI | 0.59 | 0.55 | 0.11 | 0.13 |

The model is a logistic regression fitted on 2016-2018 only and applied to 2022 unchanged.

## Limitations
- Defaults are rare (344 in development, 340 in the test), so the AUC intervals are about 0.05-0.07 wide.
- Loans with late-starting records count only if a default was seen, which slightly overstates default rates.
- The predicted probabilities are too low for 2022, so the model would need recalibrating before use.
- 2016-2018 was a benign credit period; results may not hold in a downturn.
- Sample files only (50,000 loans per year), not the full dataset.

## Next steps
- Recalibrate the model so that predicted default rates match recent vintages
- Test more origination variables (loan purpose, occupancy, interest rate)
- WoE / IV binning for a full scorecard, and a stability check (PSI)
- Markov roll-rate model compared with the observed 12-month default rate

## Tools
Python (pandas, NumPy, scikit-learn, Matplotlib), Streamlit, Jupyter

---
Developed with AI coding assistance (Claude). The data-cleaning rules, default definition and choice of samples are my own decisions.
