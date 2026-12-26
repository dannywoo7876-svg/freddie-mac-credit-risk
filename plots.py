"""Figures used in the README, the notebooks and the dashboard."""

import matplotlib.pyplot as plt

DEV_COLOR, TEST_COLOR = '#257de0', '#f47230'
TITLES = {'fico': 'FICO score', 'ltv': 'LTV (%)', 'dti': 'DTI (%)', 'model': 'FICO + LTV + DTI model'}
MIN_LOANS = 100


def _clean(ax):
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_axisbelow(True)


def plot_default_rates(bands):
    """bands: band tables stacked, with 'variable' and 'sample' columns."""
    samples = bands['sample'].unique()
    fig, axes = plt.subplots(1, bands['variable'].nunique(), figsize=(11, 3.8), sharey=True)
    for ax, (variable, part) in zip(axes, bands.groupby('variable', sort=False)):
        part = part[part['band'] != 'Missing']
        # a rate based on fewer than 100 loans would mislead, so it stays in the table only
        enough = part.groupby('band', sort=False)['known'].min() >= MIN_LOANS
        labels = enough[enough].index
        for i, (sample, color) in enumerate(zip(samples, [DEV_COLOR, TEST_COLOR])):
            rate = part[part['sample'] == sample].set_index('band').loc[labels, 'default_rate'] * 100
            bars = ax.bar([x + (i - 0.5) * 0.4 for x in range(len(labels))], rate, 0.37,
                          color=color, label=sample)
            ax.bar_label(bars, fmt='%.2f', fontsize=8, padding=2, color='#666666')
        ax.set_xticks(range(len(labels)), labels)
        ax.set_xlabel(TITLES[variable])
        ax.grid(axis='y', color='#e6e6e6')
        _clean(ax)
    axes[0].set_ylabel('12-month default rate (%)')
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc='upper center', ncols=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    return fig


def plot_auc(ranking):
    names = ['model', 'fico', 'ltv', 'dti']
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for i, (sample, color) in enumerate(zip(ranking['sample'].unique(), [DEV_COLOR, TEST_COLOR])):
        part = ranking[ranking['sample'] == sample].set_index('score').loc[names]
        y = [n + (i - 0.5) * 0.28 for n in range(len(names))]
        ax.errorbar(part['auc'], y, xerr=[part['auc'] - part['auc_low'], part['auc_high'] - part['auc']],
                    fmt='o', ms=8, lw=2, color=color, label=sample)
        for x, height in zip(part['auc_high'], y):
            ax.annotate(f"{part['auc'].iloc[y.index(height)]:.2f}", (x, height), xytext=(6, 0),
                        textcoords='offset points', va='center', fontsize=9, color='#666666')
    ax.axvline(0.5, color='#999999', lw=1, ls='--')
    ax.set_yticks(range(len(names)), [TITLES[n] for n in names])
    ax.invert_yaxis()
    ax.set_xlim(0.45, 0.85)
    ax.set_xlabel('AUC with 95% interval (0.5 = no better than chance)')
    ax.grid(axis='x', color='#e6e6e6')
    _clean(ax)
    fig.legend(loc='upper center', ncols=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    return fig
