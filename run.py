"""Run the full analysis: python run.py --data-dir path/to/data"""

import argparse

import pandas as pd

from config import DEV_YEARS, FEATURES, RESULTS_DIR, TEST_YEARS
from evaluate import band_table, fit_model, known_outcomes, ranking_power, risk_scores, riskiest_group
from pipeline import build_years
from plots import plot_auc, plot_default_rates
from validate import validate_years


def label(years):
    return str(years[0]) if len(years) == 1 else f'{min(years)}-{max(years)}'


def analyse(dev, test, dev_label, test_label):
    """Fit on the development years only, then score both samples."""
    samples = {dev_label: dev, test_label: test}
    model = fit_model(known_outcomes(dev))
    bands, ranking, summary = [], [], []

    for name, loans in samples.items():
        for col in FEATURES:
            table = band_table(loans, col)
            table.insert(0, 'variable', col)
            table.insert(0, 'sample', name)
            bands.append(table)

        known = known_outcomes(loans)
        scores = risk_scores(known, model)
        ranking.append(ranking_power(known, scores, name))
        captured, top_rate = riskiest_group(known['default_12m'], scores['model'])
        summary.append({'sample': name, 'loans': len(loans), 'known': loans['default_12m'].count(),
                        'defaults': int(loans['default_12m'].sum()),
                        'default_rate': loans['default_12m'].mean(),
                        'predicted_rate': scores['model'].mean(),
                        'defaults_in_riskiest_10pct': captured,
                        'default_rate_riskiest_10pct': top_rate})

    return (pd.concat(bands, ignore_index=True), pd.concat(ranking, ignore_index=True),
            pd.DataFrame(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', help='folder that contains sample_YYYY/')
    parser.add_argument('--dev', type=int, nargs='+', default=DEV_YEARS, help='development years')
    parser.add_argument('--test', type=int, nargs='+', default=TEST_YEARS, help='out-of-time years')
    args = parser.parse_args()
    if set(args.dev) & set(args.test):
        parser.error('a year cannot be in both --dev and --test')

    print('Validating ...')
    validation = validate_years(args.dev + args.test, args.data_dir)
    print('Building the default flag ...')
    dev, test = build_years(args.dev, args.data_dir), build_years(args.test, args.data_dir)
    bands, ranking, summary = analyse(dev, test, label(args.dev), label(args.test))

    RESULTS_DIR.mkdir(exist_ok=True)
    tables = {'validation': validation, 'default_rates': bands, 'ranking_power': ranking, 'summary': summary}
    for name, table in tables.items():
        table.round(5).to_csv(RESULTS_DIR / f'{name}.csv', index=False)
    plot_default_rates(bands).savefig(RESULTS_DIR / 'default_rates.png', dpi=200)
    plot_auc(ranking).savefig(RESULTS_DIR / 'ranking_power.png', dpi=200)

    print(summary.round(4).to_string(index=False))
    print(ranking.round(3).to_string(index=False))
    print(f'Saved to {RESULTS_DIR}')


if __name__ == '__main__':
    main()
