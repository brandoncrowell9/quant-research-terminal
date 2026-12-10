"""European Black-Scholes estimates; rates and volatility are annual decimals."""
import math
import numpy as np
import pandas as pd

def greeks(s,k,t,r,q,v,call=True):
    if not all(math.isfinite(x) for x in (s,k,t,r,q,v)) or min(s,k,t,v)<=0:
        return dict.fromkeys(['Model price','Delta','Gamma','Theta/day','Vega/1%','Rho/1%'],float('nan'))
    N=lambda x: .5*(1+math.erf(x/math.sqrt(2)))
    d1=(math.log(s/k)+(r-q+v*v/2)*t)/(v*math.sqrt(t)); d2=d1-v*math.sqrt(t)
    a=math.exp(-q*t); b=math.exp(-r*t); pdf=math.exp(-d1*d1/2)/math.sqrt(2*math.pi)
    sign=1 if call else -1
    return {'Model price':sign*(s*a*N(sign*d1)-k*b*N(sign*d2)), 'Delta':sign*a*N(sign*d1), 'Gamma':a*pdf/(s*v*math.sqrt(t)), 'Theta/day':(-s*a*pdf*v/(2*math.sqrt(t))+sign*q*s*a*N(sign*d1)-sign*r*k*b*N(sign*d2))/365, 'Vega/1%':s*a*pdf*math.sqrt(t)/100,'Rho/1%':sign*k*t*b*N(sign*d2)/100}

def enrich(chain,s,t,r,q,call):
    z=chain.copy()
    for c in ['bid','ask','volume','openInterest','impliedVolatility','strike']:
        z[c]=pd.to_numeric(z.get(c,pd.Series(np.nan,index=z.index)),errors='coerce')
    valid=(z.bid>0)&(z.ask>=z.bid)
    z['Mid']=((z.bid+z.ask)/2).where(valid)
    z['Spread %']=((z.ask-z.bid)/z.Mid*100).where(valid)
    g=pd.DataFrame([greeks(s,k,t,r,q,v,call) for k,v in zip(z.strike,z.impliedVolatility)],index=z.index)
    z=z.join(g)
    z['Model minus mid']=z['Model price']-z.Mid
    z['Liquidity score']=(z.volume.where(z.volume>=0).rank(pct=True)+z.openInterest.where(z.openInterest>=0).rank(pct=True)+z['Spread %'].rank(pct=True,ascending=False))/3*100
    return z
