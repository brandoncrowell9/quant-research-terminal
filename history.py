import pandas as pd
import yfinance as yf

FIELDS={'assets':('b','Total Assets'),'income':('i','Net Income'),'cfo':('c','Operating Cash Flow'),'revenue':('i','Total Revenue'),'gross':('i','Gross Profit'),'debt':('b','Total Debt'),'cash':('b','Cash And Cash Equivalents'),'equity':('b','Stockholders Equity'),'ebit':('i','EBIT'),'current_assets':('b','Current Assets'),'current_liabilities':('b','Current Liabilities'),'long_debt':('b','Long Term Debt'),'ppe':('b','Net PPE'),'capex':('c','Capital Expenditure'),'retained':('b','Retained Earnings'),'liabilities':('b','Total Liabilities Net Minority Interest'),'issuance':('c','Common Stock Issuance')}
def fetch_history(ticker):
    t=yf.Ticker(ticker); frames={'b':t.balance_sheet,'i':t.income_stmt,'c':t.cashflow}; data={}
    for key,(src,label) in FIELDS.items():
        f=frames[src]
        if label in f.index: data[key]=f.loc[label]
    h=pd.DataFrame(data); h.index=pd.to_datetime(h.index); h=h.sort_index()
    return h, t.info.get('marketCap',float('nan'))
