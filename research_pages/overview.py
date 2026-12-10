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
    st.header('Market overview')
    st.caption('Start here: explore market trends and find companies worth researching.')
    a,b,c=st.columns(3); a.metric('Universe records',len(d)); b.metric('Filtered records',len(x)); c.metric('Sectors',x.sector.nunique())
    def navigate(target):
        st.session_state['nav']=target
    left,right=st.columns(2)
    with left:
        st.subheader('BUY research')
        z=x.dropna(subset=['GPA','BM']).copy()
        z['Score']=(z.GPA.rank(pct=True)+z.BM.rank(pct=True))/2
        z=z[(z.GPA.rank(pct=True)>=.7)&(z.BM.rank(pct=True)>=.7)].sort_values('Score',ascending=False)
        st.caption(f'{len(z)} candidates · default 70th percentile thresholds')
        st.dataframe(z[['ticker','name','Score']].head(5),hide_index=True,use_container_width=True)
        st.button('Open BUY screener',on_click=navigate,args=('BUY screener',),use_container_width=True)
    with right:
        st.subheader('SELL accounting-risk candidates')
        z=x.dropna(subset=['STA','Scaled_NOA']).copy()
        z=z[(z.STA>=z.STA.quantile(.8))&(z.Scaled_NOA>=z.Scaled_NOA.quantile(.8))].sort_values('STA',ascending=False)
        st.caption(f'{len(z)} candidates · both accrual flags at 80th percentile')
        st.dataframe(z[['ticker','name','STA']].head(5),hide_index=True,use_container_width=True)
        st.button('Open SELL screener',on_click=navigate,args=('SELL screener',),use_container_width=True)
    st.divider()
    st.subheader('Market performance')
    st.caption('Track major markets using ETFs. Charts use historical adjusted closing prices from Yahoo Finance, not live quotes.')
    symbol=st.selectbox('Benchmark',['SPY','QQQ','DIA','IWM','XIU.TO'])
    period=st.radio('Chart range',['1M','3M','6M','1Y'],horizontal=True,index=3)
    if st.button('Load market history'): st.session_state['market_loaded']=True
    if st.session_state.get('market_loaded'):
        try:
            p=prices(symbol)
            if p.empty: st.warning('No prices returned.')
            else:
                p=p.loc[p.index>=p.index.max()-pd.DateOffset(months={'1M':1,'3M':3,'6M':6,'1Y':12}[period])]
                close=p.Close.dropna()
                if close.empty: st.warning('No valid closes.')
                else:
                    a,b=st.columns(2); a.metric('Latest adjusted close',f'{close.iloc[-1]:,.2f}'); b.metric('Period return',f'{(close.iloc[-1]/close.iloc[0]-1):+.2%}')
                    st.caption(f'Last observation: {close.index[-1].date()} · source currency')
                    fig=px.area(close.rename('Adjusted close').reset_index(),x=close.index.name or 'index',y='Adjusted close',color_discrete_sequence=['#18734d']); fig.update_layout(height=300,margin=dict(l=10,r=10,t=10,b=10)); show(fig,440)
        except Exception as e: st.warning(f'Market history unavailable: {e}')
    st.divider()
    st.subheader('Research universe')
    coverage=x[['GPA','BM','STA','Scaled_NOA']].notna().sum()
    st.caption('How many companies have usable figures for each financial measure? Missing figures are excluded.')
    with st.expander('Data coverage by financial measure'):
        st.dataframe(coverage.rename('Available records').to_frame(),use_container_width=True)
    a,b=st.tabs(['Companies by industry','Value vs profitability'])
    with a:
        fig=px.bar(x.groupby('sector').size().reset_index(name='Companies').sort_values('Companies'),x='Companies',y='sector',orientation='h',color_discrete_sequence=['#18734d']); fig.update_layout(height=360,margin=dict(l=10,r=10,t=10,b=10),yaxis_title=None); show(fig,440)
    with b:
        fig=px.scatter(x,x='BM',y='GPA',color='sector',hover_name='ticker',labels={'BM':'Book-to-market','GPA':'Gross profitability'},color_discrete_sequence=COLORS); fig.update_layout(height=360,margin=dict(l=10,r=10,t=10,b=10),showlegend=True); show(fig,440)
