import numpy as np
import pandas as pd

def analyze(prices, weights):
    p=prices.apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan).sort_index().dropna(how='any')
    if p.index.has_duplicates or p.shape[1]==0: raise ValueError('Unique dates and at least one holding are required.')
    if len(p)<30 or (p<=0).any().any(): raise ValueError('At least 30 common positive price observations are required.')
    w=np.asarray(weights,dtype=float)
    if w.ndim!=1 or not np.isfinite(w).all() or len(w)!=p.shape[1] or (w<0).any() or not np.isclose(w.sum(),1): raise ValueError('Weights must total 100%.')
    r=p.pct_change().dropna(); returns=pd.DataFrame({'Selected allocation':r@w,'Equal weight':r.mean(axis=1)})
    wealth=pd.concat([pd.DataFrame([[1.,1.]],index=p.index[:1],columns=returns.columns),(1+returns).cumprod()]); drawdown=wealth/wealth.cummax()-1
    years=(p.index[-1]-p.index[0]).days/365.25
    stats=pd.DataFrame({'Total return':wealth.iloc[-1]-1,'Annualized return':wealth.iloc[-1]**(1/years)-1,'Annualized volatility':returns.std()*np.sqrt(252),'Maximum drawdown':drawdown.min(),'Sharpe (zero risk-free)':returns.mean()/returns.std().replace(0,np.nan)*np.sqrt(252)})
    return wealth,drawdown,stats,r.corr()
