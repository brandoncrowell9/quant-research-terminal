import numpy as np
import pandas as pd
from financial_engine import annual_metrics

def summarize(ticker, h, cap):
    if h.empty: raise ValueError('No annual statements returned')
    m, flags = annual_metrics(h, cap)
    row=m.iloc[-1]
    result={'ticker':ticker,'Fiscal date':str(m.index[-1].date()),'Status':'Retrieved'}
    for k in ['Greenblatt ROC','F-score','F-score coverage','Altman Z conventional','FCF','Gross margin','ROA','Current ratio','Enterprise yield','FCF yield']:
        result[k]=row.get(k,np.nan)
    return result

def rank_magic(frame):
    z=frame.copy()
    z['Magic rank']=np.nan
    if not {'Greenblatt ROC','Enterprise yield'}.issubset(z): return z
    eligible=z[['Greenblatt ROC','Enterprise yield']].replace([np.inf,-np.inf],np.nan).dropna()
    eligible=eligible[(eligible>0).all(axis=1)]
    ranks=eligible.rank(ascending=False,method='average').sum(axis=1).rank(method='min')
    z.loc[ranks.index,'Magic rank']=ranks
    return z

def render(st, universe, fetch):
    st.header('Fundamental screener')
    st.caption('Annual statement research • Batch collection • Downloadable results')
    st.warning('Enterprise yields and Altman scores require market capitalization and statements in the same currency. Confirm this independently before interpreting them. Altman Z is intended for public manufacturing firms; other industries are not directly comparable.')
    pool=universe[~universe.sector.isin(['Financial Services','Financials','Real Estate'])].sort_values('market_cap',ascending=False).drop_duplicates('ticker')
    st.caption('Financial and real estate sectors excluded from this screening universe. Collection order is largest market cap first (source currency).')
    tickers=pool.ticker.tolist()
    if not tickers: st.info('No eligible companies in current filters.'); return
    store=st.session_state.setdefault('fundamental_results',{})
    pending=[s for s in tickers if s not in store]
    a,b,c=st.columns(3); a.metric('Eligible universe',len(tickers)); b.metric('Attempted',len(tickers)-len(pending)); c.metric('Retrieved',sum(store.get(s,{}).get('Status')=='Retrieved' for s in tickers))
    size=st.selectbox('Companies per batch',[5,10,20],index=0)
    if st.button('Collect next batch',disabled=not pending):
        progress=st.progress(0.0); status=st.empty(); batch=pending[:size]
        for i,s in enumerate(batch):
            status.write(f'Retrieving {s} ({i+1}/{len(batch)})')
            try:
                h,cap=fetch(s); store[s]=summarize(s,h,cap)
            except Exception as e: store[s]={'ticker':s,'Status':f'Unavailable: {type(e).__name__}: {str(e)[:180]}'}
            progress.progress((i+1)/len(batch))
        st.rerun()
    if st.button('Retry failed companies'):
        for s in list(store):
            if store[s]['Status']!='Retrieved': del store[s]
        st.rerun()
    rows=[store[s] for s in tickers if s in store]
    if not rows: st.info('Collect a batch to begin.'); return
    frame=pd.DataFrame(rows).merge(pool[['ticker','name','sector']],on='ticker',how='left')
    st.download_button('Download collected data',frame.to_csv(index=False),'fundamentals.csv')
    confirmed=st.checkbox('I verified currency consistency for the companies being compared')
    z=rank_magic(frame) if confirmed else frame.drop(columns=['Enterprise yield','FCF yield','Altman Z conventional'],errors='ignore')
    mode=st.selectbox('Screening method',['All collected metrics','Piotroski F-score','Greenblatt Magic Formula','Altman Z (manufacturing only)'])
    if mode=='Piotroski F-score':
        if 'F-score' in z: z=z[z['F-score'].notna()].sort_values('F-score',ascending=False)
        else: z=z.iloc[:0]
        st.caption('Only complete nine-signal scores are ranked.')
    elif mode=='Greenblatt Magic Formula':
        z=z[z['Magic rank'].notna()].sort_values('Magic rank') if confirmed and 'Magic rank' in z else z.iloc[:0]
        st.caption('Positive EBIT yields and returns on capital only; equal-weight rank sum within collected eligible companies. Currency confirmation required.')
    elif mode=='Altman Z (manufacturing only)':
        st.caption('Confirm manufacturing classification manually. Conventional Z below 1.81 indicates elevated distress risk, not a bankruptcy prediction.')
        selected=st.multiselect('Verified public manufacturing companies',z.ticker.tolist())
        z=z[z.ticker.isin(selected)].sort_values('Altman Z conventional') if confirmed and 'Altman Z conventional' in z else z.iloc[:0]
    st.dataframe(z,hide_index=True,use_container_width=True)
    st.caption('Results cover collected companies only, not the entire universe until all batches finish. Session results reset when the session ends; download to retain them. Annual data is not point-in-time backtest data.')
