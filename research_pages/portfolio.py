from chart_style import show, trend, bars, COLORS
from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import yfinance as yf
from financial_engine import enrich, composite, annual_metrics, weighted_factors, FACTOR_GROUPS
from history import fetch_history



def render(d, x, history, prices, table, page):
    from portfolio_engine import analyze
    st.header('Portfolio allocation and risk')
    symbols=st.multiselect('Holdings',sorted(d.ticker.unique()),max_selections=5)
    if symbols:
        weights=[col.number_input(f'{s} weight (%)',0.0,100.0,100.0/len(symbols),key=s) for col,s in zip(st.columns(min(len(symbols),3))*2,symbols)]
        st.metric('Total allocation',f'{sum(weights):.2f}%')
        if sum(weights)>0: show(px.pie(names=symbols,values=weights,hole=.55,color_discrete_sequence=COLORS),350)
        valid=abs(sum(weights)-100)<.001
        if not valid: st.warning('Weights must sum to 100%.')
        st.caption('See how your chosen weights would have performed in the past. The model resets weights daily, uses adjusted prices, assumes one currency and excludes fees and taxes. It does not test historical stock selection.')
        confirmed=st.checkbox('I have verified all selected securities use the same quote currency')
        if st.button('Analyze historical risk',disabled=not(valid and confirmed)):
            try:
                series={}
                for s in symbols:
                    h=prices(s)
                    if h.empty: raise ValueError(f'No historical prices for {s}')
                    v=h['Close'].copy(); v.index=pd.to_datetime(v.index).tz_localize(None).normalize(); series[s]=v
                wealth,dd,stats,corr=analyze(pd.DataFrame(series),np.array(weights)/100)
                st.caption(f'Common history: {wealth.index[0].date()} to {wealth.index[-1].date()}')
                st.subheader('Growth of $1'); trend(wealth,ylabel='Growth of $1'); st.subheader('Drawdown'); trend(dd,percent=True,ylabel='Decline from peak')
                st.dataframe(stats.style.format({k:'{:.2%}' for k in stats.columns if k!='Sharpe (zero risk-free)'}).format({'Sharpe (zero risk-free)':'{:.2f}'})); st.subheader('Daily return correlations'); st.dataframe(corr); st.download_button('Download risk metrics',stats.to_csv(),'portfolio_risk.csv')
            except Exception as e: st.error(f'Historical analysis unavailable: {e}')
