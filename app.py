from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import yfinance as yf
from financial_engine import enrich, composite, annual_metrics, weighted_factors, FACTOR_GROUPS
from history import fetch_history

st.set_page_config(page_title='Quantitative Research Terminal',page_icon='📈',layout='wide')
st.markdown('''<style>
.block-container {padding-top: 2.4rem; max-width: 1500px;}
[data-testid="stSidebar"] {background:#e8f1ec; border-right:1px solid #c5d9ce;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:0.5rem;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:10px 12px; border-radius:9px; background:#f8fbf9; border:1px solid #d5e4db; width:100%; min-height:44px;}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:#d6e9de; border-color:#17664e;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#17664e; border-color:#17664e;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {color:#ffffff !important; font-weight:700;}
[data-testid="stSidebar"] [role="radiogroup"] label p {font-size:1rem; font-weight:600; line-height:1.35;}
@media(min-width: 1000px) {[data-testid="stSidebar"][aria-expanded="true"] {min-width:320px; width:320px;}}
.sidebar-brand {background:#123e30; color:white; padding:18px 16px; border-radius:12px; margin-bottom:12px;}
.sidebar-brand strong {font-size:1.25rem; color:white;}
.sidebar-brand small {color:#d1e8db; font-size:.85rem;}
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
st.title('Quantitative Research Terminal')
st.caption('Find companies, compare financial health and explore investment strategies.')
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
pages=['Overview','BUY screener','SELL screener','Factor lab','Fundamental screener','Company research','Valuation lab','Franchise quality','Ownership signals','Portfolio','Backtesting','Options research']
st.sidebar.markdown('<div class="sidebar-brand"><strong>QUANTITATIVE RESEARCH TERMINAL</strong><br><small>Your investment research workspace</small></div>',unsafe_allow_html=True)
st.sidebar.markdown('**EXPLORE THE TERMINAL**')
labels = {'Overview':'01  Market overview','BUY screener':'02  BUY candidates','SELL screener':'03  SELL risk flags','Factor lab':'04  Factor rankings','Fundamental screener':'05  Fundamental screening','Company research':'06  Company research','Valuation lab':'07  Valuation lab','Franchise quality':'08  Franchise quality','Ownership signals':'09  Ownership signals','Portfolio':'10  Portfolio risk','Backtesting':'11  Historical backtesting','Options research':'12  Options modelling'}
page=st.sidebar.radio('Research desk',pages,key='nav',format_func=lambda p: labels[p],label_visibility='collapsed')
st.sidebar.divider()
if st.session_state.get('research_ticker'):
    st.sidebar.caption('Research focus: ' + str(st.session_state['research_ticker']))
st.sidebar.markdown('**FILTER COMPANIES**')
st.sidebar.caption('Narrow the list by industry or company size.')
sectors=st.sidebar.multiselect('Sectors',sorted(d.sector.dropna().unique()))
minimum=st.sidebar.number_input('Minimum company value (millions, original currency)',min_value=0,value=0)
x=d[d.market_cap>=minimum*1e6].copy()
if sectors: x=x[x.sector.isin(sectors)]
st.caption('About the data: Company figures come from a saved dataset, not live quotes. Currencies may differ. Use these results for research, not automatic trades.')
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
    st.info('Live options quotes are paused. You can still estimate option prices or upload your own quotes.')
import_module('research_pages.' + routes[page]).render(d, x, history, prices, table, page)
