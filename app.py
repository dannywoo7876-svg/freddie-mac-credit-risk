"""Dashboard on the saved results: streamlit run app.py (no raw data needed)."""

import pandas as pd
import streamlit as st

from config import RESULTS_DIR
from plots import TITLES, plot_auc, plot_default_rates

st.set_page_config(page_title='Freddie Mac credit risk', layout='wide')


def read(name):
    return pd.read_csv(RESULTS_DIR / f'{name}.csv')


summary, ranking, bands, validation = map(read, ['summary', 'ranking_power', 'default_rates', 'validation'])
dev, test = summary.iloc[0], summary.iloc[-1]
auc = ranking[ranking['sample'].astype(str) == str(test['sample'])].set_index('score')['auc']

st.title('Can origination data pick out 12-month defaults?')
st.subheader('It ranks risk, but it cannot pick out individual defaults.')
st.write(
    f"Trained on {dev['sample']} loans and tested on {test['sample']}, a model with credit score, LTV and DTI "
    f"puts {test['defaults_in_riskiest_10pct']:.0%} of defaults in the riskiest 10% of loans. "
    f"Even so, {1 - test['default_rate_riskiest_10pct']:.0%} of the loans in that group did not default."
)

cols = st.columns(4)
cols[0].metric(f"Model AUC, {test['sample']}", f"{auc['model']:.2f}")
cols[1].metric(f"FICO alone, {test['sample']}", f"{auc['fico']:.2f}")
cols[2].metric('Loans analysed', f"{summary['loans'].sum():,}")
cols[3].metric('Defaults', f"{summary['defaults'].sum():,}")

ranks, rates, checks, method = st.tabs(['Ranking power', 'Default rates', 'Data checks', 'Method'])

with ranks:
    st.pyplot(plot_auc(ranking), width='content')
    st.dataframe(ranking.assign(score=ranking['score'].map(TITLES)).round(3), hide_index=True)
    st.write(
        f"The model expected a default rate of {test['predicted_rate']:.2%} in {test['sample']}; "
        f"the actual rate was {test['default_rate']:.2%}. The order of risk held, the level did not."
    )

with rates:
    st.pyplot(plot_default_rates(bands))
    st.caption('Bands with fewer than 100 loans are in the table but not in the chart.')
    variable = st.selectbox('Variable', list(bands['variable'].unique()), format_func=TITLES.get)
    table = bands[bands['variable'] == variable].drop(columns='variable')
    st.dataframe(table.assign(default_rate=(table['default_rate'] * 100).round(2))
                 .rename(columns={'default_rate': 'default rate (%)'}), hide_index=True)

with checks:
    table = validation.pivot(index=['check', 'action'], columns='vintage', values='rows_flagged').rename(columns=str)
    st.dataframe(table.reset_index(), hide_index=True)

with method:
    st.markdown("""
- **Default:** 90+ days behind, or property acquired (RA), within 12 months of the first payment.
- **Unknown outcomes:** loans whose first 12 months are not fully visible, with no default seen, are left out.
- **HARP refinances:** excluded, because income was not re-checked.
- **Model:** logistic regression on FICO, LTV and DTI, fitted on the development years only.
""")
