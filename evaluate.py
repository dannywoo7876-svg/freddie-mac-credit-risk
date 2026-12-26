"""Default rates by band and ranking power (AUC, Gini, KS)."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from config import BANDS, FEATURES

# +1 = a higher value should mean more risk
DIRECTION = {'fico': -1, 'ltv': 1, 'dti': 1}


def band_table(loans, col):
    bins, labels = BANDS[col]
    band = pd.cut(loans[col], bins=bins, labels=labels).cat.add_categories('Missing').fillna('Missing')
    table = loans.groupby(band, observed=False)['default_12m'].agg(
        loans='size', known='count', defaults='sum', default_rate='mean')
    table.index.name = 'band'
    return table.reset_index()


def known_outcomes(loans):
    return loans.dropna(subset=['default_12m', *FEATURES])


def fit_model(dev):
    model = make_pipeline(StandardScaler(), LogisticRegression())
    return model.fit(dev[FEATURES], dev['default_12m'])


def risk_scores(loans, model):
    scores = {col: sign * loans[col] for col, sign in DIRECTION.items()}
    scores['model'] = model.predict_proba(loans[FEATURES])[:, 1]
    return pd.DataFrame(scores, index=loans.index)


def auc_interval(y, score, n_boot=500, seed=0):
    rng = np.random.default_rng(seed)
    y, score = np.asarray(y), np.asarray(score)
    # only the defaults are resampled: a few hundred defaults drive the uncertainty, not the 49,000+ good loans
    bad, good = score[y == 1], np.sort(score[y == 0])
    wins = (np.searchsorted(good, bad, 'left') + np.searchsorted(good, bad, 'right')) / 2 / len(good)
    draws = rng.choice(wins, (n_boot, len(wins))).mean(axis=1)
    return np.quantile(draws, [0.025, 0.975])


def ranking_power(loans, scores, sample):
    y = loans['default_12m']
    rows = []
    for name in scores:
        auc = roc_auc_score(y, scores[name])
        low, high = auc_interval(y, scores[name])
        fpr, tpr, _ = roc_curve(y, scores[name])
        rows.append({'sample': sample, 'score': name, 'loans': len(y), 'defaults': int(y.sum()),
                     'auc': auc, 'auc_low': low, 'auc_high': high,
                     'gini': 2 * auc - 1, 'ks': (tpr - fpr).max()})
    return pd.DataFrame(rows)


def riskiest_group(y, score, share=0.10):
    """For the riskiest `share` of loans: share of all defaults found there, and their default rate."""
    top = y.loc[score.sort_values(ascending=False).index[:int(len(score) * share)]]
    return top.sum() / y.sum(), top.mean()
