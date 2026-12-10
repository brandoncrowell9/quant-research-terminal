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
pages=['Overview','BUY screener','SELL screener','Factor lab','Fundamental screener','Company research','Valuation lab','Franchise quality','Ownership signals','Options research','Portfolio']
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
elif page=='Fundamental screener':
    from fundamental_screen import render
    render(st,x,history)
elif page=='Company research':
    st.header('Company financial analysis')
    symbol=st.selectbox('Ticker',sorted(d.ticker.unique())); row=d[d.ticker==symbol].iloc[0]; st.subheader(row['name'])
    def fmt(v): return f'{v:.2%}' if pd.notna(v) else 'N/A'
    for col,k in zip(st.columns(4),['GPA','BM','Earnings yield','ROA ending']): col.metric(k,fmt(row.get(k,np.nan)))
    a,b,c=st.tabs(['Snapshot ratios','Annual statements','Methodology'])
    with a:
        keys=['GPA','BM','STA','Scaled_NOA','Earnings yield','Gross profits yield','Cash flow yield','ROA ending','ROE ending','Debt/equity','Cash flow/assets']
        st.dataframe(pd.DataFrame({'Metric':keys,'Value':[row.get(k,np.nan) for k in keys]}),hide_index=True,use_container_width=True)
        st.caption('Ratios are decimals; cash flow yield is operating cash flow / enterprise value proxy, not free cash flow yield.')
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
                    st.subheader('Profitability through time'); st.line_chart(m[['ROA','Gross margin','Greenblatt ROC']]); st.subheader('Free cash flow'); st.bar_chart(m['FCF'])
                    st.subheader('Financial strength indicators'); st.dataframe(f.T,use_container_width=True)
                    st.caption('1 = passed, 0 = failed, blank = missing. Altman Z is intended for public manufacturing firms; current market cap is used only for latest valuation.')
                    st.dataframe(m.drop(columns=['Altman Z slide example'],errors='ignore')); st.download_button('Download annual ratios',m.to_csv(),'annual_ratios.csv'); st.dataframe(h)
            except Exception as e: st.error(f'Data retrieval failed: {e}')
    with c:
        st.markdown('**Value:** book-to-market and earnings yields. **Quality:** gross profitability, accruals and operating assets. **Financial strength:** Piotroski nine-indicator score and conventional Altman Z. **Capital efficiency:** EBIT / (net PPE + net working capital). Missing inputs remain unavailable. Snapshot and annual data may refer to different periods.')
elif page=='Valuation lab':
    from valuation_engine import render
    render(st,d,history)
elif page=='Franchise quality':
    from franchise_engine import render
    render(st,x,history)
elif page=='Ownership signals':
    from ownership_engine import render
    render(st,x)
elif page=='Options research':
    from options_engine import enrich, greeks
    import time
    import json
    import urllib.request
    import urllib.parse
    st.header('Options research terminal')
    st.caption('Free research modes. Model estimates are hypothetical; imported and Yahoo quotes may be stale.')
    mode=st.radio('Research mode',['Theoretical modelling','CSV import','Listed contracts','Independent calculator'],horizontal=True)
    if mode=='Independent calculator':
        st.caption('Manual hypothetical inputs only; no market data required. European model, excluding fees and early exercise.')
        a,b,c=st.columns(3)
        spot=a.number_input('Underlying price',min_value=.01,value=100.)
        strike=b.number_input('Strike price',min_value=.01,value=100.)
        days=c.number_input('Days to expiration',1,1826,365)
        a,b,c=st.columns(3)
        vol=a.number_input('Annual volatility (%)',.01,500.,20.)/100
        rate=b.number_input('Risk-free rate (%)',-5.,25.,5.)/100
        div=c.number_input('Dividend yield (%)',0.,30.,0.)/100
        call=st.radio('Option type',['Call','Put'],horizontal=True)=='Call'
        g=greeks(spot,strike,days/365,rate,div,vol,call)
        for col,(label,value) in zip(st.columns(3),list(g.items())[:3]): col.metric(label,f'{value:.4f}')
        for col,(label,value) in zip(st.columns(3),list(g.items())[3:]): col.metric(label,f'{value:.4f}')
        premium=st.number_input('Assumed premium per share',min_value=0.,value=5.)
        n=st.number_input('Contracts',1,100,1); multiplier=st.number_input('Shares per contract',1,10000,100)
        be=strike+premium if call else strike-premium
        a,b,c=st.columns(3); a.metric('Break-even',f'{be:.2f}' if be>=0 else 'Not attainable'); b.metric('Maximum loss',f'{premium*n*multiplier:,.2f}'); c.metric('Maximum net payoff','Unlimited' if call else f'{(strike-premium)*n*multiplier:,.2f}')
        grid=np.linspace(0,max(spot,strike,be)*1.6,250); intrinsic=np.maximum(grid-strike,0) if call else np.maximum(strike-grid,0)
        fig=px.line(x=grid,y=(intrinsic-premium)*n*multiplier,labels={'x':'Underlying price at expiry','y':'Net payoff'},color_discrete_sequence=['#18734d']); fig.add_hline(y=0,line_dash='dash'); st.plotly_chart(fig,use_container_width=True)
        st.stop()
    provider='Yahoo Finance'
    buy=x.dropna(subset=['GPA','BM']).copy(); buy=buy[(buy.GPA.rank(pct=True)>=.7)&(buy.BM.rank(pct=True)>=.7)]
    sell=x.dropna(subset=['STA','Scaled_NOA']).copy(); sell=sell[(sell.STA>=sell.STA.quantile(.8))&(sell.Scaled_NOA>=sell.Scaled_NOA.quantile(.8))]
    scope=st.radio('Underlying universe',['All filtered stocks','BUY candidates','SELL candidates'],horizontal=True)
    pool={'All filtered stocks':x,'BUY candidates':buy,'SELL candidates':sell}[scope]
    if pool.empty: st.info('No stocks in this selection.'); st.stop()
    symbol=st.selectbox('Underlying',sorted(pool.ticker.unique())); side=st.radio('Contract type',['Calls','Puts'],horizontal=True)
    horizon=st.selectbox('Expiration horizon',['0–6 months','6–12 months','1–2 years','2–5 years']) if mode!='Theoretical modelling' else None
    if mode in ['Theoretical modelling','CSV import']:
        st.caption('All monetary inputs must use the same currency. No account or API key needed.')
        if st.button('Load historical stock inputs'):
            try:
                h=prices(symbol); close=h.Close.dropna(); hv=float(close.pct_change().std()*np.sqrt(252))
                if len(close)<20 or not np.isfinite(hv) or hv<=0: raise ValueError('Insufficient history')
                st.session_state['free_spot_'+symbol]=float(close.iloc[-1]); st.session_state['free_vol_'+symbol]=hv*100
                st.session_state['free_date_'+symbol]=str(close.index[-1].date())
            except Exception as e: st.warning(f'Historical data unavailable: {e}. Enter inputs manually.')
        if 'free_date_'+symbol in st.session_state: st.caption('Historical adjusted close observation: '+st.session_state['free_date_'+symbol]+'. Editable inputs; not live quotes.')
        else: st.caption('Initial price and volatility are illustrative defaults, not observations for this ticker.')
        a,b,c,e=st.columns(4)
        spot=a.number_input('Underlying price',.01,1000000.,100.,key='free_spot_'+symbol)
        vol=b.number_input('Annual volatility (%)',.01,500.,20.,key='free_vol_'+symbol)/100
        rate=c.number_input('Risk-free rate (%)',-5.,25.,4.)/100
        div=e.number_input('Dividend yield (%)',0.,30.,0.)/100
        call=side=='Calls'
        if mode=='Theoretical modelling':
            st.warning('Hypothetical strikes and maturities only. These are not listed contracts or market quotes.')
            months=st.multiselect('Model maturities (months)',[1,3,6,12,24,36,60],default=[6,12,24,36,60])
            rows=[]
            for m in months:
                for ratio in np.linspace(.7,1.3,13):
                    k=round(spot*ratio,2)
                    rows.append({'Maturity months':m,'strike':k,**greeks(spot,k,m/12,rate,div,vol,call)})
            z=pd.DataFrame(rows)
            if z.empty: st.info('Select a maturity.'); st.stop()
            z['Assumed premium']=z['Model price'].clip(lower=0)
        else:
            st.caption('Upload your own actual contract observations. Required columns: ticker, expiration (YYYY-MM-DD), type (call/put), strike, bid, ask. Optional: volume, openInterest, impliedVolatility (decimal).')
            st.download_button('Download empty CSV template','ticker,expiration,type,strike,bid,ask,volume,openInterest,impliedVolatility\n','options_template.csv')
            upload=st.file_uploader('Options chain CSV',type=['csv'])
            if upload is None: st.stop()
            try:
                raw=pd.read_csv(upload); required={'ticker','expiration','type','strike','bid','ask'}
                if not required.issubset(raw.columns): raise ValueError('Missing columns: '+', '.join(sorted(required-set(raw.columns))))
                raw=raw[(raw.ticker.astype(str).str.upper()==symbol.upper()) & (raw.type.astype(str).str.lower().str.strip()==('call' if call else 'put'))].copy()
                raw['expiration']=pd.to_datetime(raw.expiration,errors='coerce'); today=pd.Timestamp.now(tz='UTC').tz_localize(None).normalize()
                lo,hi={'0–6 months':(0,6),'6–12 months':(6,12),'1–2 years':(12,24),'2–5 years':(24,60)}[horizon]
                raw=raw[(raw.expiration>today+pd.DateOffset(months=lo))&(raw.expiration<=today+pd.DateOffset(months=hi))]
                for col in ['strike','bid','ask','impliedVolatility']:
                    raw[col]=pd.to_numeric(raw.get(col,pd.Series(np.nan,index=raw.index)),errors='coerce')
                raw=raw[np.isfinite(raw.strike)&(raw.strike>0)]
                if raw.empty: st.info('No valid imported rows match this ticker, side and horizon.'); st.stop()
                rows=[]
                for _,row in raw.iterrows():
                    v=row.impliedVolatility if np.isfinite(row.impliedVolatility) and row.impliedVolatility>0 else vol
                    rows.append({**row.to_dict(),'Volatility used':v,'Volatility source':'Imported IV' if v==row.impliedVolatility else 'Manual assumption',**greeks(spot,row.strike,(row.expiration-today).days/365,rate,div,v,call)})
                z=pd.DataFrame(rows); z['Assumed premium']=z.ask.where(np.isfinite(z.ask)&(z.ask>0))
                st.warning('User-supplied observations; source, freshness and accuracy are not independently verified.')
            except Exception as e: st.error(f'CSV import failed: {e}'); st.stop()
        st.dataframe(z,hide_index=True,use_container_width=True)
        st.download_button('Download research CSV',z.to_csv(index=False),'options_analysis.csv')
        idx=st.selectbox('Inspect row',range(len(z)),format_func=lambda i:f"{z.iloc[i].get('Maturity months',z.iloc[i].get('expiration'))} | Strike {z.iloc[i].strike:.2f}")
        row=z.iloc[idx]; strike=float(row.strike)
        default=float(row['Assumed premium']) if pd.notna(row['Assumed premium']) else 5.
        premium=st.number_input('Assumed premium per share (editable)',0.,value=default,key=f'free_premium_{mode}_{symbol}_{side}_{idx}_{strike}_{default}')
        n=st.number_input('Contracts',1,100,1); multiplier=st.number_input('Shares per contract',1,10000,100)
        be=strike+premium if call else strike-premium
        a,b,c=st.columns(3); a.metric('Break-even',f'{be:.2f}' if be>=0 else 'Not attainable'); b.metric('Maximum loss',f'{premium*n*multiplier:,.2f}'); c.metric('Maximum net payoff','Unlimited' if call else f'{(strike-premium)*n*multiplier:,.2f}')
        grid=np.linspace(0,max(spot,strike,be)*1.6,250); intrinsic=np.maximum(grid-strike,0) if call else np.maximum(strike-grid,0)
        fig=px.line(x=grid,y=(intrinsic-premium)*n*multiplier,labels={'x':'Underlying price at expiry','y':'Net payoff'},color_discrete_sequence=['#18734d']); fig.add_hline(y=0,line_dash='dash'); st.plotly_chart(fig,use_container_width=True)
        st.caption('European model; long options only. Excludes fees, taxes and early exercise. Verify contract multiplier for actual contracts.')
        st.stop()
    @st.cache_data(ttl=300,show_spinner=False)
    def option_dates(symbol):
        for attempt in range(2):
            try:
                dates=list(yf.Ticker(symbol).options)
                if dates: return dates
                error='Yahoo returned an empty expiration list; availability cannot be confirmed.'
            except Exception as exc: error=f'{type(exc).__name__}: {exc}'
            if attempt==0: time.sleep(1)
        raise RuntimeError(error)
    @st.cache_data(ttl=300,show_spinner=False)
    def option_data(symbol,exp,side):
        t=yf.Ticker(symbol); h=t.history(period='3mo',auto_adjust=False); c=t.option_chain(exp)
        return h, c.calls if side=='Calls' else c.puts
    if st.button('Find contracts'): st.session_state['option_request']=(symbol,side,horizon,provider)
    if st.session_state.get('option_request')==(symbol,side,horizon,provider):
        try:
            today=pd.Timestamp.now(tz='UTC').tz_localize(None).normalize(); lo,hi={'0–6 months':(0,6),'6–12 months':(6,12),'1–2 years':(12,24),'2–5 years':(24,60)}[horizon]
            raw_dates=option_dates(symbol)
            st.caption(f'Provider returned {len(raw_dates)} expiration dates.')
            dates=[v for v in raw_dates if (pd.Timestamp(v)>=today if lo==0 else pd.Timestamp(v)>today+pd.DateOffset(months=lo)) and pd.Timestamp(v)<=today+pd.DateOffset(months=hi)]
            if not dates: st.info('No listed expirations in this range. Try another horizon or ticker.'); st.stop()
            exp=st.selectbox('Expiration',dates)
            h,chain=option_data(symbol,exp,side)
            if h.empty or chain.empty: st.warning('Price history or option chain unavailable.'); st.stop()
            close=h.Close.dropna(); s=float(close.iloc[-1]); days=(pd.Timestamp(exp)-today).days
            hv=close.pct_change().std()*np.sqrt(252)
            a,b,c=st.columns(3); a.metric('Last underlying close',f'{s:.2f}'); b.metric('Days to expiry',days); c.metric('Historical volatility (3M)',f'{hv:.1%}')
            st.caption(f'Underlying observation: {close.index[-1].date()} · source currency. Same-day contracts have no model Greeks here.')
            a,b=st.columns(2); r=a.number_input('Annual risk-free rate (%)',-5.,25.,4.)/100; q=b.number_input('Annual dividend yield (%)',0.,30.,0.)/100
            st.caption('Editable assumptions, not retrieved rates. Greeks use quoted implied volatility; model ignores early exercise.')
            z=enrich(chain,s,days/365,r,q,side=='Calls')
            liquid=st.checkbox('Only contracts with valid two-sided quotes',value=True)
            if liquid: z=z[z.Mid.notna()]
            if z.empty: st.info('No matching contracts. Disable the quote filter to inspect the chain.'); st.stop()
            z=z.sort_values('Liquidity score',ascending=False,na_position='last')
            cols=['contractSymbol','strike','bid','ask','Mid','Spread %','volume','openInterest','impliedVolatility','Model price','Delta','Gamma','Theta/day','Vega/1%','Rho/1%','Liquidity score']
            table(z,cols,'options_research')
            st.caption('Liquidity score equally weights relative volume, open interest and tight spreads within this chain; missing inputs remain unranked. Not a return forecast.')
            contract=st.selectbox('Inspect contract',z.contractSymbol.tolist()); row=z[z.contractSymbol==contract].iloc[0]; strike=float(row.strike)
            a,b,c=st.columns(3); a.metric('Theoretical price',f"{row['Model price']:.3f}"); b.metric('Delta',f"{row.Delta:.3f}"); c.metric('Gamma',f"{row.Gamma:.4f}")
            a,b,c=st.columns(3); a.metric('Theta / day',f"{row['Theta/day']:.4f}"); b.metric('Vega / 1 vol point',f"{row['Vega/1%']:.4f}"); c.metric('Rho / 1 rate point',f"{row['Rho/1%']:.4f}")
            st.subheader('Long option payoff at expiration')
            default=float(row.ask) if pd.notna(row.ask) and row.ask>0 else 0.
            premium=st.number_input('Assumed premium per share',min_value=0.,value=default,key='premium_'+contract)
            n=st.number_input('Contracts',1,100,1); multiplier=st.number_input('Shares per contract (verify deliverable)',1,10000,100)
            be=strike+premium if side=='Calls' else strike-premium
            a,b,c=st.columns(3); a.metric('Break-even',f'{be:.2f}' if be>=0 else 'Not attainable'); b.metric('Maximum loss',f'{premium*n*multiplier:,.2f}'); c.metric('Maximum net payoff','Unlimited' if side=='Calls' else f'{(strike-premium)*n*multiplier:,.2f}')
            grid=np.linspace(0,max(s,strike,be)*1.6,250); intrinsic=np.maximum(grid-strike,0) if side=='Calls' else np.maximum(strike-grid,0)
            fig=px.line(x=grid,y=(intrinsic-premium)*n*multiplier,labels={'x':'Underlying price at expiry','y':'Net payoff (source currency)'},color_discrete_sequence=['#18734d']); fig.add_hline(y=0,line_dash='dash'); st.plotly_chart(fig,use_container_width=True)
            st.caption('Long options only; excludes fees, taxes and early exercise. A zero premium is not a verified free contract. Verify currency, contract multiplier and deliverable before use.')
        except Exception as e: st.error(f'Options data unavailable ({type(e).__name__}): {e}'); st.info('Try again or switch to Independent calculator. This is not confirmation that no contracts exist.')
else:
    from portfolio_engine import analyze
    st.header('Portfolio allocation and risk')
    symbols=st.multiselect('Holdings',sorted(d.ticker.unique()),max_selections=5)
    if symbols:
        weights=[st.number_input(f'{s} weight (%)',0.0,100.0,100.0/len(symbols),key=s) for s in symbols]
        st.metric('Total allocation',f'{sum(weights):.2f}%')
        if sum(weights)>0: st.plotly_chart(px.pie(names=symbols,values=weights),use_container_width=True)
        valid=abs(sum(weights)-100)<.001
        if not valid: st.warning('Weights must sum to 100%.')
        st.caption('Historical comparison assumes daily rebalancing, adjusted closes, no fees or taxes, and a common currency. This is not a point-in-time strategy backtest.')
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
                st.subheader('Growth of $1'); st.line_chart(wealth); st.subheader('Drawdown'); st.line_chart(dd)
                st.dataframe(stats.style.format({k:'{:.2%}' for k in stats.columns if k!='Sharpe (zero risk-free)'}).format({'Sharpe (zero risk-free)':'{:.2f}'})); st.subheader('Daily return correlations'); st.dataframe(corr); st.download_button('Download risk metrics',stats.to_csv(),'portfolio_risk.csv')
            except Exception as e: st.error(f'Historical analysis unavailable: {e}')
