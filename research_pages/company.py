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
    st.header('Company financial analysis')
    symbols=sorted(d.ticker.unique())
    selected=st.session_state.get('research_ticker')
    symbol=st.selectbox('Ticker',symbols,index=symbols.index(selected) if selected in symbols else 0)
    st.session_state['research_ticker']=symbol
    row=d[d.ticker==symbol].iloc[0]; st.subheader(row['name'])
    st.caption(f"{symbol} · {row.get('sector', 'Sector unavailable')} · supplied snapshot")
    def jump(target):
        st.session_state['research_ticker'] = symbol
        st.session_state['nav'] = target
    for col, target in zip(st.columns(3), ['Valuation lab', 'Franchise quality', 'Ownership signals']):
        col.button(target, on_click=jump, args=(target,), use_container_width=True)
    st.divider()
    def fmt(v): return f'{v:.2%}' if pd.notna(v) else 'N/A'
    for col,k in zip(st.columns(4),['GPA','BM','Earnings yield','ROA ending']): col.metric(k,fmt(row.get(k,np.nan)))
    a,b,c=st.tabs(['Snapshot ratios','Annual statements','Methodology'])
    with a:
        keys=['GPA','BM','STA','Scaled_NOA','Earnings yield','Gross profits yield','Cash flow yield','ROA ending','ROE ending','Debt/equity','Cash flow/assets']
        st.dataframe(pd.DataFrame({'Metric':keys,'Value':[row.get(k,np.nan) for k in keys]}),hide_index=True,use_container_width=True)
        st.caption('A ratio of 0.10 means 10%. Cash flow yield compares cash from operations with estimated company value, before capital spending.')
        with st.expander('Raw snapshot'): st.dataframe(row.to_frame('Snapshot value'))
    with b:
        if st.button('Retrieve annual financials'): st.session_state['annual_symbol']=symbol
        if st.session_state.get('annual_symbol')==symbol:
            try:
                h,cap=history(symbol)
                if h.empty: st.warning('No annual statements returned by provider.')
                else:
                    m,f=annual_metrics(h,cap); latest=m.iloc[-1]
                    st.caption(f'Latest fiscal period: {h.index[-1].date()}')
                    a1,a2,a3=st.columns(3); a1.metric('Piotroski F-score',f"{latest['F-score']:.0f}/9" if pd.notna(latest['F-score']) else 'N/A'); a2.metric('F-score coverage',f"{latest['F-score coverage']:.0f}/9"); a3.metric('Greenblatt ROC',fmt(latest['Greenblatt ROC']))
                    st.subheader('Profitability through time'); trend(m[['ROA','Gross margin','Greenblatt ROC']],percent=True,ylabel='Profitability'); st.subheader('Free cash flow'); bars(m['FCF'],ylabel='Free cash flow (reporting currency)')
                    st.subheader('Financial strength indicators'); st.dataframe(f.T,use_container_width=True)
                    st.caption('1 means the company meets the test, 0 means it does not, and a blank means data is missing. Altman Z estimates financial distress for publicly traded manufacturers. Current market value is used only for the latest valuation.')
                    with st.expander('Detailed annual ratios and financial statements'):
                        st.dataframe(m.drop(columns=['Altman Z slide example'],errors='ignore')); st.download_button('Download annual ratios',m.to_csv(),'annual_ratios.csv'); st.dataframe(h)
            except Exception as e: st.error(f'Data retrieval failed: {e}')
    with c:
        st.markdown('**Value:** Is the stock inexpensive compared with its assets and earnings? **Quality:** Does the business earn strong profits backed by cash? **Financial strength:** Piotroski checks nine signs of financial health; Altman Z estimates distress risk for manufacturers. **Capital efficiency:** Greenblatt ROC measures operating profit relative to property, equipment and working capital. Missing figures are left blank. Saved and annual figures may cover different dates.')
