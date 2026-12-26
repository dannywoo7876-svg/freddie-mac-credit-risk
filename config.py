"""Project settings. The data folder can be set with --data-dir or FREDDIE_DATA_DIR."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / 'results'

DEV_YEARS = [2016, 2017, 2018]
TEST_YEARS = [2022]

FEATURES = ['fico', 'ltv', 'dti']

# 80% LTV: mortgage insurance is usually required above it
# 43% DTI: the former Qualified Mortgage limit
BANDS = {
    'fico': ([300, 619, 679, 739, 850], ['<620', '620-679', '680-739', '740+']),
    'ltv': ([0, 60, 80, 90, 998], ['<=60', '60-80', '80-90', '>90']),
    'dti': ([-1, 36, 43, 65], ['<=36', '36-43', '>43']),
}


def data_path(kind, year, data_dir=None):
    """Path of one sample file. kind is 'orig' or 'perf'."""
    base = Path(data_dir or os.environ.get('FREDDIE_DATA_DIR') or ROOT / 'data')
    path = base / f'sample_{year}' / f'sample_{kind}_{year}.txt'
    if not path.exists():
        raise FileNotFoundError(f'{path} not found. See "Data" in README.md for the download steps.')
    return path
