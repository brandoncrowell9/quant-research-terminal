import numpy as np
import pandas as pd

def ratio(a,b):
    return a.div(b.where(b>0)).replace([np.inf,-np.inf],np.nan)

def enrich(d):
    d=d.copy()
    for c in ['market_cap','total_assets','net_income','operating_cash_flow','gross_profit','stockholders_equity','cash','total_debt']:
        d[c]=pd.to_numeric(d[c],errors='coerce')
    for c in ['GPA','BM','STA','Scaled_NOA']:
        d[c]=pd.to_numeric(d[c],errors='coerce').replace([np.inf,-np.inf],np.nan)
    d['TEV_proxy']=d.market_cap+d.total_debt-d.cash
    for name,a,b in [('Earnings yield','net_income','market_cap'),('Gross profits yield','gross_profit','TEV_proxy'),('Cash flow yield','operating_cash_flow','TEV_proxy'),('ROA ending','net_income','total_assets'),('ROE ending','net_income','stockholders_equity'),('Debt/equity','total_debt','stockholders_equity'),('Cash flow/assets','operating_cash_flow','total_assets')]:
        d[name]=ratio(d[a],d[b])
    return d

def composite(d, factors):
    x=d.copy()
    for c in factors:
        x[c]=pd.to_numeric(x[c],errors='coerce').replace([np.inf,-np.inf],np.nan)
    x=x.dropna(subset=list(factors)).copy()
    for c,high in factors.items():
        x[c+' rank']=x[c].rank(ascending=not high,method='average')
    x['Rank sum']=x[[c+' rank' for c in factors]].sum(axis=1)
    x['Composite rank']=x['Rank sum'].rank(method='min').astype(int)
    return x.sort_values(['Composite rank','ticker'])

def annual_metrics(h, market_cap):
    h=h.sort_index().copy()
    def c(k): return pd.to_numeric(h[k],errors='coerce') if k in h else pd.Series(np.nan,index=h.index)
    a=c('assets'); ni=c('income'); cf=c('cfo'); rev=c('revenue'); gp=c('gross'); debt=c('debt'); cash=c('cash'); eq=c('equity'); ebit=c('ebit'); ca=c('current_assets'); cl=c('current_liabilities'); nwc=ca-cl
    # Do not treat gaps in annual statements as consecutive years.
    consecutive=h.index.to_series().diff().dt.days.between(300,430)
    def prior(s): return s.shift().where(consecutive)
    roa=ratio(ni,prior(a)); cfo=ratio(cf,prior(a)); lev=ratio(c('long_debt'),a); liq=ratio(ca,cl); margin=ratio(gp,rev); turn=ratio(rev,prior(a))
    def flag(x,y,op): return op(x,y).astype(float).where(x.notna() & y.notna())
    zero=pd.Series(0.,index=h.index)
    flags=pd.DataFrame({'Positive ROA':flag(roa,zero,lambda x,y:x>y),'Positive CFO':flag(cfo,zero,lambda x,y:x>y),'Improving ROA':flag(roa,prior(roa),lambda x,y:x>y),'CFO exceeds ROA':flag(cfo,roa,lambda x,y:x>y),'Lower leverage':flag(lev,prior(lev),lambda x,y:x<y),'Higher liquidity':flag(liq,prior(liq),lambda x,y:x>y),'No equity issuance':flag(c('issuance'),zero,lambda x,y:x==y),'Higher margin':flag(margin,prior(margin),lambda x,y:x>y),'Higher turnover':flag(turn,prior(turn),lambda x,y:x>y)})
    out=pd.DataFrame({'ROA':roa,'CFO/assets':cfo,'Gross margin':margin,'Asset turnover':turn,'Current ratio':liq,'Greenblatt ROC':ratio(ebit,c('ppe')+nwc),'Franchise ROC pre-tax':ratio(ebit,debt+eq-cash),'FCF':cf-c('capex').abs(),'F-score':flags.sum(axis=1,min_count=9),'F-score coverage':flags.notna().sum(axis=1)})
    # Current market capitalization is not historical market capitalization.
    if len(h):
        t=h.index[-1]; tev=market_cap+debt.loc[t]-cash.loc[t]
        for name,num in [('Enterprise yield',ebit.loc[t]),('FCF yield',out.loc[t,'FCF']),('Normalized EBIT yield',ebit.dropna().tail(3).mean() if ebit.notna().sum()>=3 else np.nan)]: out.loc[t,name]=num/tev if tev>0 else np.nan
        x=[ratio(nwc,a),ratio(c('retained'),a),ratio(ebit,a),ratio(pd.Series(market_cap,index=h.index),c('liabilities')),ratio(rev,a)]
        vals=[s.loc[t] for s in x]
        out.loc[t,'Altman Z conventional']=np.dot(vals,[1.2,1.4,3.3,.6,.999]); out.loc[t,'Altman Z slide example']=np.dot(vals,[.012,.014,.033,.006,.999])
    return out,flags

# Snapshot-only model. All active metrics must be present for a comparable score.
FACTOR_GROUPS = {
    'Value': {'BM': True, 'Earnings yield': True, 'Gross profits yield': True},
    'Profitability': {'GPA': True, 'ROA ending': True, 'ROE ending': True},
    'Accounting quality': {'STA': False, 'Scaled_NOA': False},
    'Financial strength proxy': {'Debt/equity': False, 'Cash flow/assets': True},
}

def weighted_factors(d, weights):
    active = {g: float(weights.get(g, 0)) for g in FACTOR_GROUPS if weights.get(g, 0)>0}
    if not active or not np.isclose(sum(active.values()),100):
        raise ValueError('Active weights must total 100%.')
    metrics = {k:v for g in active for k,v in FACTOR_GROUPS[g].items()}
    x=d.copy()
    for k in metrics:
        x[k]=pd.to_numeric(x[k],errors='coerce').replace([np.inf,-np.inf],np.nan)
    coverage=x[list(metrics)].notna().sum().rename('Available records')
    x=x.dropna(subset=list(metrics)).copy()
    x['Weighted score']=0.0
    for g,w in active.items():
        cols=[]
        for k,high in FACTOR_GROUPS[g].items():
            col=k+' percentile'; cols.append(col)
            x[col]=100*x[k].rank(pct=True,ascending=high,method='average')
        x[g+' score']=x[cols].mean(axis=1)
        x[g+' contribution']=x[g+' score']*w/100
        x['Weighted score']+=x[g+' contribution']
    x['Weighted rank']=x['Weighted score'].rank(ascending=False,method='min').astype(int)
    return x.sort_values(['Weighted rank','ticker']),coverage
