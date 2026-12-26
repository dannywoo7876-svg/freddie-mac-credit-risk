"""Raw sample files -> one row per loan with a 12-month default flag."""

import numpy as np
import pandas as pd

from config import data_path
from freddie_layout import ORIG_COLS, ORIG_SENTINELS, PERF_COLS, load

PERF_USE = ['loan_id', 'period', 'delinq_status', 'loan_age', 'zero_balance_code']
WINDOW = 12


def load_orig(year, data_dir=None):
    orig = load(data_path('orig', year, data_dir), ORIG_COLS)
    for col, code in ORIG_SENTINELS.items():
        orig[col] = pd.to_numeric(orig[col]).replace(code, np.nan)
    orig['first_payment_date'] = pd.to_datetime(orig['first_payment_date'], format='%Y%m')
    return orig


def load_perf(year, data_dir=None):
    perf = load(data_path('perf', year, data_dir), PERF_COLS, usecols=PERF_USE)
    perf['period'] = pd.to_datetime(perf['period'], format='%Y%m')
    perf['delinq_num'] = pd.to_numeric(perf['delinq_status'], errors='coerce')
    return perf


def exclude_harp(orig):
    # HARP refinances were not fully underwritten: DTI is missing and LTV can exceed 100%
    return orig[orig['harp_flag'] != 'Y'].copy()


def add_months_since_first_payment(perf, orig):
    # loan_age restarts after a modification, so months are counted from the first payment date
    perf = perf.merge(orig[['loan_id', 'first_payment_date']], on='loan_id', how='inner')
    perf['months_since_fp'] = ((perf['period'].dt.year - perf['first_payment_date'].dt.year) * 12
                               + (perf['period'].dt.month - perf['first_payment_date'].dt.month))
    return perf


def default_flag(perf):
    """1 = 90+ days behind or RA within 12 months, 0 = no default, NaN = not fully observed."""
    window = perf[perf['months_since_fp'].between(0, WINDOW - 1)]
    bad = (window['delinq_num'] >= 3) | (window['delinq_status'] == 'RA')

    months = perf.groupby('loan_id')['months_since_fp']
    start, last = months.min(), months.max()
    flag = bad.groupby(window['loan_id']).any().reindex(start.index).astype(float)

    # a default could sit in the months before the records start, so 0 would be too optimistic
    flag[(start >= 1) & (flag != 1)] = np.nan
    flag[start > WINDOW] = np.nan

    paid_off = perf.loc[perf['zero_balance_code'] == '01', 'loan_id'].unique()
    flag[(last < 0) & last.index.isin(paid_off)] = 0
    return flag


def build_year(year, data_dir=None):
    orig = exclude_harp(load_orig(year, data_dir))
    perf = add_months_since_first_payment(load_perf(year, data_dir), orig)
    orig['default_12m'] = orig['loan_id'].map(default_flag(perf))
    orig['vintage'] = year
    return orig


def build_years(years, data_dir=None):
    return pd.concat([build_year(y, data_dir) for y in years], ignore_index=True)
