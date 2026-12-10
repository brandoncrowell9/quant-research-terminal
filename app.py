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
[data-testid="stSidebar"] label {font-weight:500;}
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
pages=['Overview','BUY screener','SELL screener','Factor lab','Company research','Options research','Portfolio']
st.sidebar.markdown('### Research workspace')
page=st.sidebar.radio('Research desk',pages,key='nav',label_visibility='collapsed')
st.sidebar.divider()
st.sidebar.caption('UNIVERSE FILTERS')
sectors=st.sidebar.multiselect('Sectors',sorted(d.sector.dropna().unique()))
minimum=st.sidebar.number_input('Minimum market cap (millions, source currency)',min_value=0,value=0)
x=d[d.market_cap>=minimum*1e6].copy()
if sectors: x=x[x.sector.isin(sectors)]
st.caption('Fundamental snapshot from supplied dataset; not live quotes. Currency comparability has not been verified. Signals are research candidates, not trade instructions.')
def table(frame,cols,key):
    st.dataframe(frame[cols],hide_index=True,use_container_width=True)
    st.download_button('Download CSV',frame.to_csv(index=False),key+'.csv',key=key)
if page=='Overview':
    st.header('Market overview')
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
        st.subheader('SELL research')
        z=x.dropna(subset=['STA','Scaled_NOA']).copy()
        z=z[(z.STA>=z.STA.quantile(.8))&(z.Scaled_NOA>=z.Scaled_NOA.quantile(.8))].sort_values('STA',ascending=False)
        st.caption(f'{len(z)} candidates · both accrual flags at 80th percentile')
        st.dataframe(z[['ticker','name','STA']].head(5),hide_index=True,use_container_width=True)
        st.button('Open SELL screener',on_click=navigate,args=('SELL screener',),use_container_width=True)
    st.subheader('Market performance')
    st.caption('ETF proxies · adjusted daily closes from Yahoo Finance; not live quotes.')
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
                    fig=px.area(close.rename('Adjusted close').reset_index(),x=close.index.name or 'index',y='Adjusted close',color_discrete_sequence=['#18734d']); fig.update_layout(height=300,margin=dict(l=10,r=10,t=10,b=10)); st.plotly_chart(fig,use_container_width=True)
        except Exception as e: st.warning(f'Market history unavailable: {e}')
    st.subheader('Research universe')
    a,b=st.columns(2)
    with a:
        fig=px.bar(x.groupby('sector').size().reset_index(name='Companies').sort_values('Companies'),x='Companies',y='sector',orientation='h',color_discrete_sequence=['#18734d']); fig.update_layout(height=360,margin=dict(l=10,r=10,t=10,b=10),yaxis_title=None); st.plotly_chart(fig,use_container_width=True)
    with b:
        fig=px.scatter(x,x='BM',y='GPA',color='sector',hover_name='ticker'); fig.update_layout(height=360,margin=dict(l=10,r=10,t=10,b=10),showlegend=False); st.plotly_chart(fig,use_container_width=True)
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
    st.header('Quantitative factor lab')
    mode=st.radio('Ranking methodology',['Weighted factor model','Original equal-weight rank sum'],horizontal=True)
    if mode=='Weighted factor model':
        st.caption('Snapshot research model · higher scores are better · complete cases only. Cross-currency comparability is unverified.')
        defaults=[30,25,25,20]
        weights={}
        for col,(g,metrics),default in zip(st.columns(4),FACTOR_GROUPS.items(),defaults):
            with col:
                weights[g]=st.slider(g,0,100,default,5,key='weight_'+g)
                st.caption(' · '.join(metrics))
        total=sum(weights.values()); st.metric('Total factor weight',f'{total}%')
        st.caption('Financial strength uses leverage and cash-flow proxies, not F-score or Altman Z. Insider activity is not available in this snapshot. Default weights are illustrative and untested.')
        if total!=100: st.warning('Adjust weights to total 100%.')
        else:
            z,coverage=weighted_factors(x,weights)
            a,b,c=st.columns(3); a.metric('Eligible records',len(z)); b.metric('Excluded records',len(x)-len(z)); c.metric('Coverage',f'{len(z)/len(x):.1%}' if len(x) else 'N/A')
            with st.expander('Data coverage by metric'):
                st.dataframe(coverage.to_frame(),use_container_width=True)
            if z.empty: st.info('No complete records for these factors.')
            else:
                active=[g for g,w in weights.items() if w>0]
                cols=['Weighted rank','ticker','name','sector','Weighted score']+[g+' score' for g in active]
                st.dataframe(z[cols],hide_index=True,use_container_width=True,column_config={k:st.column_config.NumberColumn(format='%.2f') for k in cols[4:]})
                st.download_button('Download full ranking and contributions',z.to_csv(index=False),'weighted_factors.csv')
                symbol=st.selectbox('Inspect company score',z.ticker.unique())
                r=z[z.ticker==symbol].iloc[0]
                detail=pd.DataFrame({'Factor':active,'Contribution':[r[g+' contribution'] for g in active],'Maximum points':[weights[g] for g in active]})
                st.plotly_chart(px.bar(detail,x='Factor',y='Contribution',color_discrete_sequence=['#18734d']),use_container_width=True)
                st.dataframe(detail,hide_index=True,use_container_width=True)
    else:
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
