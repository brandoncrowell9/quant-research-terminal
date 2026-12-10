import numpy as np
import pandas as pd

def backtest(factors, prices, benchmark, count=10, cost_bps=10):
    """Annual July formation, higher scores preferred, adjusted close execution."""
    f=factors.copy()
    required={'ticker','period_end','available_date','score'}
    if not required.issubset(f): raise ValueError('Missing factor columns: '+str(required-set(f)))
    for c in ['period_end','available_date']:
        f[c]=pd.to_datetime(f[c],errors='raise')
    f['ticker']=f.ticker.astype(str).str.strip()
    f['score']=pd.to_numeric(f.score,errors='raise')
    if not np.isfinite(f.score).all() or f[['period_end','available_date']].isna().any().any():
        raise ValueError('Invalid factor dates or scores.')
    f['eligible']=pd.concat([f.available_date,f.period_end+pd.DateOffset(months=6)],axis=1).max(axis=1)
    p=prices.copy()
    p.index=pd.to_datetime(p.index,errors='raise')
    p=p.sort_index().apply(pd.to_numeric,errors='raise')
    if p.index.has_duplicates or p.columns.has_duplicates or benchmark not in p:
        raise ValueError('Unique dates and ticker columns, including benchmark, required.')
    if not np.isfinite(p[benchmark]).all() or (p[benchmark]<=0).any():
        raise ValueError('Benchmark must have positive prices on all dates.')
    if count<1 or not 0<=cost_bps<=1000: raise ValueError('Invalid settings.')
    dates=[]
    for year in range(p.index.min().year,p.index.max().year+1):
        target=pd.Timestamp(year,7,1)
        if target<p.index.min(): continue
        possible=p.index[p.index>=target]
        if len(possible) and (possible[0]-target).days<=7: dates.append(possible[0])
    if len(dates)<2: raise ValueError('At least two July formation dates required.')
    wealth=1.; holdings={}; paths=[]; trades=[]
    for start,end in zip(dates[:-1],dates[1:]):
        eligible=f[f.eligible<start].sort_values(['period_end','available_date']).drop_duplicates('ticker',keep='last')
        chosen=eligible[eligible.ticker!=benchmark].sort_values(['score','ticker'],ascending=[False,True]).head(count).ticker.tolist()
        if len(chosen)<count: raise ValueError(f'Insufficient eligible companies at {start.date()}.')
        missing=set(chosen)-set(p.columns)
        if missing: raise ValueError(f'Missing selected ticker prices: {missing}')
        segment=p.loc[start:end,chosen]
        if not np.isfinite(segment.to_numpy()).all() or (segment<=0).any().any():
            raise ValueError(f'Missing or invalid holding prices in {start.date()} period; supply delisting-adjusted data.')
        target={t:1/count for t in chosen}
        turnover=sum(abs(target.get(t,0)-holdings.get(t,0)) for t in set(target)|set(holdings))
        wealth*=1-turnover*cost_bps/10000
        relatives=segment/segment.iloc[0]
        path=wealth*relatives.mean(axis=1)
        paths.append(path.iloc[:-1])
        wealth=float(path.iloc[-1])
        holdings=(relatives.iloc[-1]/relatives.iloc[-1].sum()).to_dict()
        trades.append({'formation':start,'end':end,'holdings':', '.join(chosen),'traded_notional_fraction':turnover})
    strategy=pd.concat(paths+[pd.Series([wealth],index=[dates[-1]])])
    result=pd.DataFrame({'Strategy':strategy,'Benchmark':p.loc[strategy.index,benchmark]/p.loc[dates[0],benchmark]})
    dd=result/result.cummax().clip(lower=1)-1
    returns=result.pct_change().dropna()
    years=(result.index[-1]-result.index[0]).days/365.25
    stats=pd.DataFrame({'Total return':result.iloc[-1]-1,'CAGR':result.iloc[-1]**(1/years)-1,'Annualized volatility':returns.std()*np.sqrt(252),'Maximum drawdown':dd.min(),'Sharpe (zero RF)':returns.mean()/returns.std().replace(0,np.nan)*np.sqrt(252)})
    return result,dd,stats,pd.DataFrame(trades)
