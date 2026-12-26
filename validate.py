"""The same data checks for every vintage, returned as one table."""

import pandas as pd

from pipeline import exclude_harp, load_orig, load_perf


def valid_ranges(year):
    # the user guide widened the LTV range from 6-105 to 1-998 for loans from Q2 2018
    return {'fico': (300, 850), 'ltv': (6, 105) if year < 2018 else (1, 998), 'dti': (0, 65)}


def validate_year(year, data_dir=None):
    orig, perf = load_orig(year, data_dir), load_perf(year, data_dir)
    model = exclude_harp(orig)
    prefix = f'F{year % 100:02d}'

    checks = [
        ('Duplicate loans', 'loan_id unique', orig['loan_id'].duplicated().sum(), 'drop'),
        ('Duplicate loan-months', '(loan_id, period) unique',
         perf.duplicated(['loan_id', 'period']).sum(), 'keep the worse status'),
        ('Performance loans not in origination', 'every loan_id in origination file',
         (~perf['loan_id'].isin(orig['loan_id'])).sum(), 'drop'),
        ('Loan ID does not match vintage', f'starts with {prefix}',
         (~orig['loan_id'].str.startswith(prefix)).sum(), 'investigate'),
        ('Unknown delinquency status', "delinq_status == 'XX'",
         (perf['delinq_status'] == 'XX').sum(), 'treat as unknown'),
        ('Months delinquent above loan age', 'delinq_status <= loan_age',
         (perf['delinq_num'] > perf['loan_age'].astype(int)).sum(),
         'keep: loan_age restarts after a modification'),
        ('HARP loans', "harp_flag == 'Y'", (orig['harp_flag'] == 'Y').sum(), 'exclude'),
    ]
    for col, (low, high) in valid_ranges(year).items():
        checks.append((f'{col.upper()} not available', 'code in user guide',
                       model[col].isna().sum(), 'Missing band'))
        checks.append((f'{col.upper()} out of range', f'{low}-{high}',
                       (model[col].notna() & ~model[col].between(low, high)).sum(), 'investigate'))

    table = pd.DataFrame(checks, columns=['check', 'rule', 'rows_flagged', 'action'])
    table.insert(0, 'vintage', year)
    return table


def validate_years(years, data_dir=None):
    return pd.concat([validate_year(y, data_dir) for y in years], ignore_index=True)
