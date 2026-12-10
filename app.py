from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import yfinance as yf
from financial_engine import enrich, composite, annual_metrics
from history import fetch_history

st.set_page_config(page_title='Quant Research Terminal',page_icon='📈',layout='wide')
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
page=st.sidebar.radio('Research desk',['Overview','BUY screener','SELL screener','Factor lab','Company research','Options research','Portfolio'])
sectors=st.sidebar.multiselect('Sectors',sorted(d.sector.dropna().unique()))
minimum=st.sidebar.number_input('Minimum market cap (millions, source currency)',min_value=0,value=0)
x=d[d.market_cap>=minimum*1e6].copy()
if sectors: x=x[x.sector.isin(sectors)]
st.caption('Fundamental snapshot from supplied dataset; not live quotes. Currency comparability has not been verified. Signals are research candidates, not trade instructions.')
def table(frame,cols,key):
    st.dataframe(frame[cols],hide_index=True,use_container_width=True)
    st.download_button('Download CSV',frame.to_csv(index=False),key+'.csv',key=key)
if page=='Overview':
    a,b,c=st.columns(3); a.metric('Universe records',len(d)); b.metric('Filtered records',len(x)); c.metric('Sectors',x.sector.nunique())
    st.subheader('Universe composition')
    st.plotly_chart(px.bar(x.groupby('sector').size().reset_index(name='Companies'),x='Companies',y='sector',orientation='h'),use_container_width=True)
    st.subheader('Profitability and value')
    st.plotly_chart(px.scatter(x,x='BM',y='GPA',color='sector',hover_name='ticker'),use_container_width=True)
    symbol=st.selectbox('Market price history',['SPY','QQQ','DIA','IWM'])
    if st.button('Load market chart'):
        try:
            p=prices(symbol)
            if p.empty: st.warning('No prices returned.')
            else: st.line_chart(p.Close)
        except Exception as e: st.error(str(e))
elif page in ['BUY screener','SELL screener']:
    st.header(page)
    if page.startswith('BUY'):
        a=st.slider('Minimum GPA percentile',50,95,70); b=st.slider('Minimum book-to-market percentile',50,95,70)
        z=x.dropna(subset=['GPA','BM']).copy(); z['GPA rank']=z.GPA.rank(pct=True); z['BM rank']=z.BM.rank(pct=True); z['Score']=(z['GPA rank']+z['BM rank'])/2
        z=z[(z['GPA rank']>=a/100)&(z['BM rank']>=b/100)].sort_values('Score',ascending=False); cols=['ticker','name','sector','GPA','BM','Score']
    else:
        a=st.slider('STA threshold percentile',50,95,80); b=st.slider('SNOA threshold percentile',50,95,80); n=st.slider('Minimum flags',1,2,2)
        z=x.dropna(subset=['STA','Scaled_NOA']).copy(); z['Flags']=(z.STA>=z.STA.quantile(a/100)).astype(int)+(z.Scaled_NOA>=z.Scaled_NOA.quantile(b/100)).astype(int); z=z[z.Flags>=n].sort_values(['Flags','STA'],ascending=False); cols=['ticker','name','sector','STA','Scaled_NOA','Flags']
    st.metric('Candidates',len(z)); table(z,cols,page)
elif page=='Factor lab':
    st.header('Composite factor ranking')
    directions={'GPA':True,'BM':True,'STA':False,'Scaled_NOA':False,'Earnings yield':True,'Gross profits yield':True,'Cash flow yield':True,'ROA ending':True,'ROE ending':True,'Debt/equity':False,'Cash flow/assets':True}
    selected=st.multiselect('Factors',list(directions),default=['GPA','BM','STA']); st.caption('Equal-weight rank sum; complete cases only. Cash flow yield uses operating cash flow, not free cash flow.')
    if selected:
        z=composite(x,{k:directions[k] for k in selected}); st.metric('Eligible records',len(z)); table(z,['Composite rank','ticker','name']+selected,'factors')
elif page=='Company research':
    st.header('Company financial analysis'); symbol=st.selectbox('Ticker',sorted(d.ticker.unique())); row=d[d.ticker==symbol].iloc[0]; st.subheader(row['name']); st.dataframe(row.to_frame('Snapshot value'))
    if st.button('Retrieve annual financials'):
        try:
            h,cap=history(symbol)
            if h.empty: st.warning('No annual statements returned.')
            else:
                m,f=annual_metrics(h,cap); st.caption('Current market cap used only for latest valuation. Altman conventional model intended for public manufacturing firms; slide variant is not used here.'); st.dataframe(m.drop(columns=['Altman Z slide example'],errors='ignore')); st.dataframe(f); st.line_chart(m[['ROA','Gross margin','Greenblatt ROC']]); st.dataframe(h)
        except Exception as e: st.error(f'Data retrieval failed: {e}')
elif page=='Options research':
    st.header('Listed options'); symbol=st.selectbox('Underlying',sorted(d.ticker.unique())); side=st.radio('Contract type',['Calls','Puts'],horizontal=True); horizon=st.selectbox('Expiration horizon',['0–6 months','6–12 months','1–2 years','2–5 years']); st.caption('Actual listed expirations only. Quotes may be delayed or unavailable.')
    if st.button('Find contracts'): st.session_state['option_request']=(symbol,side,horizon)
    if st.session_state.get('option_request')==(symbol,side,horizon):
        try:
            t=yf.Ticker(symbol); today=pd.Timestamp.now(tz='UTC').tz_localize(None).normalize(); bounds={'0–6 months':(0,6),'6–12 months':(6,12),'1–2 years':(12,24),'2–5 years':(24,60)}; lo,hi=bounds[horizon]; dates=[v for v in t.options if (pd.Timestamp(v)>=today if lo==0 else pd.Timestamp(v)>today+pd.DateOffset(months=lo)) and pd.Timestamp(v)<=today+pd.DateOffset(months=hi)]
            if not dates: st.info('No listed expirations in this range.')
            else:
                exp=st.selectbox('Expiration',dates); chain=t.option_chain(exp); z=chain.calls if side=='Calls' else chain.puts; table(z,[c for c in ['contractSymbol','strike','bid','ask','lastPrice','volume','openInterest','impliedVolatility'] if c in z],'options'); strike=st.selectbox('Strike',z.strike.tolist()); premium=st.number_input('Assumed premium per share',min_value=0.0,value=0.0); s=np.linspace(0,strike*2,150); payoff=np.maximum(s-strike,0) if side=='Calls' else np.maximum(strike-s,0); st.line_chart(pd.DataFrame({'Underlying at expiry':s,'Long option P/L per share':payoff-premium}).set_index('Underlying at expiry')); st.caption('Excludes fees; enter an actual premium to evaluate payoff.')
        except Exception as e: st.error(f'Options unavailable: {e}')
else:
    st.header('Portfolio allocation'); symbols=st.multiselect('Holdings',sorted(d.ticker.unique()),max_selections=5)
    if symbols:
        weights=[st.number_input(f'{s} weight (%)',0.0,100.0,100.0/len(symbols),key=s) for s in symbols]; st.metric('Total allocation',f'{sum(weights):.2f}%'); st.plotly_chart(px.pie(names=symbols,values=weights),use_container_width=True) if sum(weights)>0 else None
        if abs(sum(weights)-100)>.01: st.warning('Weights must sum to 100%.')
        st.caption('Allocation preview only; historical risk and backtesting are not implemented in this release.')
