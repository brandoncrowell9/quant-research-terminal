import pandas as pd
import numpy as np


def capital_history(cf, income):
    def line(frame, names):
        for name in names:
            if name in frame.index:
                return pd.to_numeric(frame.loc[name], errors='coerce')
        return pd.Series(dtype=float)
    out = pd.DataFrame({'Repurchases (reported)':line(cf,['Repurchase Of Capital Stock','Common Stock Payments']), 'Issuance (reported)':line(cf,['Common Stock Issuance']), 'Diluted average shares':line(income,['Diluted Average Shares'])}).sort_index()
    out['Repurchase outflow']=out['Repurchases (reported)'].abs()
    out['Net repurchase outflow']=out['Repurchase outflow']-out['Issuance (reported)']
    out['Share change (%)']=out['Diluted average shares'].pct_change(fill_method=None)*100
    return out.replace([np.inf,-np.inf],np.nan)


def render(st, universe):
    import yfinance as yf
    st.header('Ownership & shareholder signals')
    st.caption('Reported transactions and capital allocation • No paid data subscription')
    if universe.empty:
        st.info('No companies match your filters.'); return
    symbols=sorted(universe.ticker.dropna().unique())
    symbol=st.selectbox('Company',symbols,index=symbols.index(st.session_state.get('research_ticker')) if st.session_state.get('research_ticker') in symbols else 0,key='ownership_symbol')
    st.session_state['research_ticker']=symbol
    @st.cache_data(ttl=3600,show_spinner=False)
    def retrieve(symbol):
        t=yf.Ticker(symbol); result={}; errors={}
        for key,attr in [('cashflow','cashflow'),('income','income_stmt'),('insiders','insider_transactions'),('info','info'),('holders','institutional_holders')]:
            try: result[key]=getattr(t,attr)
            except Exception as e: errors[key]=str(e)
        return result,errors
    if st.button('Retrieve ownership data',key='ownership_fetch'): st.session_state['ownership_loaded']=symbol
    if st.session_state.get('ownership_loaded')!=symbol: return
    with st.spinner('Retrieving reported financial and ownership data…'):
        data,errors=retrieve(symbol)
    if errors: st.warning('Some sources failed: '+', '.join(errors))
    info=data.get('info') or {}
    def fmt(v,percent=False):
        try:
            v=float(v)
            if not np.isfinite(v): return 'N/A'
            return f'{v:.2%}' if percent else f'{v:,.2f}'
        except (ValueError,TypeError): return 'N/A'
    a,b,c=st.columns(3)
    a.metric('Short % of shares outstanding',fmt(info.get('sharesPercentSharesOut'),True))
    b.metric('Days to cover',fmt(info.get('shortRatio')))
    c.metric('Insider ownership',fmt(info.get('heldPercentInsiders'),True))
    date=info.get('dateShortInterest')
    st.caption('Short interest reporting date: '+(str(pd.to_datetime(date,unit='s',utc=True).date()) if isinstance(date,(int,float)) and np.isfinite(date) else 'Unavailable')+'. Days to cover is not a percentage. Ownership fields may have different reporting dates.')
    st.subheader('Share repurchases and dilution')
    h=capital_history(data.get('cashflow',pd.DataFrame()),data.get('income',pd.DataFrame()))
    if h.empty or not h.notna().any().any(): st.info('Annual capital allocation data unavailable.')
    else:
        st.dataframe(h,use_container_width=True)
        if h[['Repurchase outflow','Issuance (reported)']].notna().any().any(): st.bar_chart(h[['Repurchase outflow','Issuance (reported)']])
        if h['Diluted average shares'].notna().any(): st.line_chart(h['Diluted average shares'])
        st.caption('Cash flows in statement currency. Diluted weighted-average shares are a proxy, not period-end shares; splits and compensation can affect comparisons. Net repurchases require both inputs.')
        st.download_button('Download capital history',h.to_csv(),symbol+'_capital.csv')
    st.subheader('Reported insider transactions')
    tx=data.get('insiders')
    if not isinstance(tx,pd.DataFrame) or tx.empty: st.info('No insider records returned; this does not establish that no trades occurred.')
    else:
        st.dataframe(tx,use_container_width=True,hide_index=True)
        st.download_button('Download insider records',tx.to_csv(index=False),symbol+'_insiders.csv')
    st.caption('Raw provider descriptions are retained. Grants, exercises, gifts and routine trading plans are not automatically classified as discretionary purchases or sales.')
    st.subheader('Institutional holders')
    holders=data.get('holders')
    if isinstance(holders,pd.DataFrame) and not holders.empty: st.dataframe(holders,use_container_width=True,hide_index=True)
    else: st.info('Institutional holder data unavailable.')
    st.caption('Institutional ownership does not establish activist intent. Review original filings for confirmation.')
    st.markdown('[SEC EDGAR filings](https://www.sec.gov/edgar/search/) · [Canadian SEDI insider reports](https://www.sedi.ca/)')
