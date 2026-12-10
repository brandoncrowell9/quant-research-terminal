from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import yfinance as yf
from financial_engine import enrich, composite, annual_metrics, weighted_factors, FACTOR_GROUPS
from history import fetch_history

st.set_page_config(page_title='Quant Research Terminal',page_icon='📈',layout='wide')
st.markdown('''<style>
.block-container {padding-top: 2.4rem; max-width: 1500px;}
[data-testid="stSidebar"] {background:#edf3ef;}
[data-testid="stMetric"] {border:1px solid #dce6df; border-radius:12px; padding:14px; background:#ffffff;}
[data-testid="stMetricValue"] {color:#163d30;}
[data-testid="stSidebar"] label {font-weight:500; color:#172e28;}
[data-testid="stMetricLabel"] {color:#304b42;}
[data-testid="stMetricDelta"] {font-weight:600;}
[data-testid="stSidebar"] [role="radiogroup"] {gap:0.35rem;}
.stButton button {border-radius:8px; font-weight:600;}
[data-testid="stDataFrame"] {border:1px solid #dce6df; border-radius:8px;}
@media(max-width: 700px) {.block-container {padding-top:1.5rem; padding-left:1rem; padding-right:1rem;}}
</style>''', unsafe_allow_html=True)
st.title('Quant Research Terminal')
st.caption('Equity research · Financial statement analysis · Quantitative screening')
@st.cache_data
def load():
    return enrich(pd.read_csv(Path(__file__).parent/'universe.csv'))
@st.cache_data(ttl=3600)
def history(symbol):
    return fetch_history(symbol)
@st.cache_data(ttl=900)
def prices(symbol):
    return yf.Ticker(symbol).history(period='1y',auto_adjust=True)
d=load()
pages=['Overview','BUY screener','SELL screener','Factor lab','Fundamental screener','Company research','Valuation lab','Franchise quality','Ownership signals','Options research','Portfolio','Backtesting']
st.sidebar.markdown('### Research workspace')
st.sidebar.caption('Screen · investigate · value · test')
labels = {'Overview':'01  Market overview','BUY screener':'02  BUY candidates','SELL screener':'03  SELL risk flags','Factor lab':'04  Factor rankings','Fundamental screener':'05  Fundamental screening','Company research':'06  Company research','Valuation lab':'07  Valuation lab','Franchise quality':'08  Franchise quality','Ownership signals':'09  Ownership signals','Portfolio':'10  Portfolio risk','Backtesting':'11  Historical backtesting','Options research':'12  Options modelling'}
page=st.sidebar.radio('Research desk',pages,key='nav',format_func=lambda p: labels[p],label_visibility='collapsed')
st.sidebar.divider()
if st.session_state.get('research_ticker'):
    st.sidebar.caption('Research focus: ' + str(st.session_state['research_ticker']))
st.sidebar.caption('UNIVERSE FILTERS')
sectors=st.sidebar.multiselect('Sectors',sorted(d.sector.dropna().unique()))
minimum=st.sidebar.number_input('Minimum market cap (millions, source currency)',min_value=0,value=0)
x=d[d.market_cap>=minimum*1e6].copy()
if sectors: x=x[x.sector.isin(sectors)]
st.caption('DATA STATUS  |  Supplied fundamental snapshot · Currency comparability unverified · Research only')
def table(frame,cols,key):
    st.dataframe(frame[cols],hide_index=True,use_container_width=True)
    st.download_button('Download CSV',frame.to_csv(index=False),key+'.csv',key=key)
from importlib import import_module
routes = {
    'Overview': 'overview', 'BUY screener': 'screeners',
    'SELL screener': 'screeners', 'Factor lab': 'factors',
    'Fundamental screener': 'fundamentals', 'Company research': 'company',
    'Valuation lab': 'valuation', 'Franchise quality': 'franchise',
    'Ownership signals': 'ownership', 'Options research': 'options',
    'Portfolio': 'portfolio', 'Backtesting': 'backtesting',
}
if page == 'Options research':
    st.info('Automatic listed options retrieval is paused; modelling and CSV import remain available.')
import_module('research_pages.' + routes[page]).render(d, x, history, prices, table, page)
