"""Freddie Mac Single-Family Loan-Level Dataset (sample files) - column layout.

Source: Freddie Mac SFLLD General User Guide (July 2026 version).
The sample files are pipe-delimited ('|') and have NO header row,
so we pass the column names ourselves.

Check on load: the number of columns in the file must match these lists.
If it doesn't, the layout has changed - stop and re-check the guide.
"""

import pandas as pd

ORIG_COLS = [
    'fico', 'first_payment_date', 'first_time_buyer', 'maturity_date', 'msa',
    'mi_pct', 'num_units', 'occupancy', 'cltv', 'dti',
    'orig_upb', 'ltv', 'orig_rate', 'channel', 'prepay_penalty',
    'amort_type', 'state', 'property_type', 'postal_code', 'loan_id',
    'loan_purpose', 'orig_term', 'num_borrowers', 'seller_name', 'super_conforming',
    'pre_harp_loan_id', 'special_program', 'harp_flag', 'valuation_method', 'io_flag',
    'vantage_score',
]

PERF_COLS = [
    'loan_id', 'period', 'current_upb', 'delinq_status', 'loan_age',
    'remaining_months', 'defect_settlement_date', 'mod_flag', 'zero_balance_code', 'zero_balance_date',
    'current_rate', 'non_interest_upb', 'ddlpi', 'mi_recoveries', 'net_sales_proceeds',
    'non_mi_recoveries', 'total_expenses', 'legal_costs', 'maintenance_costs', 'taxes_insurance',
    'misc_expenses', 'actual_loss', 'cum_mod_cost', 'rate_step_flag', 'payment_deferral_flag',
    'eltv', 'zero_balance_removal_upb', 'delinq_accrued_interest', 'disaster_delinq_flag', 'borrower_assistance',
    'current_period_mod_cost', 'interest_bearing_upb', 'mi_cancel_flag', 'servicer_name', 'cramdown_costs',
]

# "Not available" codes from the user guide -> should become NaN before analysis
ORIG_SENTINELS = {
    'fico': 9999, 'vantage_score': 9999,
    'dti': 999, 'ltv': 999, 'cltv': 999, 'mi_pct': 999,
    'num_units': 99, 'num_borrowers': 99,
}


def load(path, cols, usecols=None, nrows=None): # path: file path; cols: column names to attach; usecols/nrows are optional
    """Read a pipe-delimited Freddie Mac file.

    1. Read only the first row and check the column count against `cols`.
    2. Read the file with our column names. `usecols` (a list of names)
       keeps only the columns we need, which saves memory.
    Everything is read as text (dtype=str) so codes like '00' or 'RA'
    are not changed; we convert types ourselves later.
    """
    first_row = pd.read_csv(path, sep='|', header=None, nrows=1)
    if first_row.shape[1] != len(cols):
        raise ValueError(
            f'{path}: file has {first_row.shape[1]} columns, layout has {len(cols)}. '
            'Check the file layout before going on.'
        )
    return pd.read_csv(path, sep='|', header=None, names=cols,
                       usecols=usecols, dtype=str, nrows=nrows) # names=cols: use our column names; dtype=str: avoid errors such as reading '00' as 0
