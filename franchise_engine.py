import numpy as np
import pandas as pd

def analyze(h, tax=.25):
    h=h.sort_index().copy()
    def col(k): return pd.to_numeric(h[k],errors='coerce') if k in h else pd.Series(np.nan,index=h.index)
    def ratio(a,b): return a/b.where(b>0)
    rev=col('revenue'); ebit=col('ebit'); capital=col('debt')+col('equity')-col('cash')
    return pd.DataFrame({'Revenue':rev,'EBIT':ebit,'Net income':col('income'),'FCF':col('cfo')-col('capex').abs(),'Gross margin':ratio(col('gross'),rev),'EBIT margin':ratio(ebit,rev),'After-tax ROC':ratio(ebit*(1-tax),capital),'ROA':ratio(col('income'),col('assets').shift(1)),'Revenue growth':ratio(rev,rev.shift(1))-1}).replace([np.inf,-np.inf],np.nan)

def render(st, universe, fetch):
    st.header('Franchise quality & earning power')
    st.caption('Multi-year financial durability • Normalized valuation • Explicit data coverage')
    pool=universe.drop_duplicates('ticker'); pool=pool[~pool.sector.isin(['Financial Services','Financials','Real Estate'])]
    if pool.empty: st.info('No eligible companies in current filters.'); return
    symbols=sorted(pool.ticker.unique())
    symbol=st.selectbox('Company',symbols,index=symbols.index(st.session_state.get('research_ticker')) if st.session_state.get('research_ticker') in symbols else 0,key='franchise_symbol')
    st.session_state['research_ticker']=symbol
    st.subheader(str(pool.loc[pool.ticker==symbol,'name'].iloc[0]))
    tax=st.slider('Assumed normalized tax rate (%)',0,50,25,key='franchise_tax')/100
    years=st.selectbox('Annual periods to analyze',[3,4,5],key='franchise_years')
    if st.button('Retrieve financial history',key='franchise_fetch'): st.session_state['franchise_loaded']=symbol
    if st.session_state.get('franchise_loaded')!=symbol: return
    try: h,cap=fetch(symbol)
    except Exception as e: st.error(f'Financial history unavailable: {e}'); return
    if h.empty: st.warning('No annual statements returned.'); return
    m=analyze(h,tax).tail(years); st.caption(f'{len(m)} annual periods returned; latest fiscal date {m.index[-1].date()}. Financial and real estate firms excluded.')
    def fmt(v): return f'{v:.1%}' if pd.notna(v) else 'N/A'
    a,b,c=st.columns(3); a.metric('Median after-tax ROC',fmt(m['After-tax ROC'].median())); b.metric('Median EBIT margin',fmt(m['EBIT margin'].median())); c.metric('Positive FCF periods',f"{(m.FCF>0).sum()}/{m.FCF.count()}" if m.FCF.count() else 'N/A')
    st.subheader('Profitability and capital efficiency'); st.line_chart(m[['Gross margin','EBIT margin','After-tax ROC','ROA']]*100); st.caption('Chart values are percentages. ROC uses ending debt + equity − cash and an assumed tax rate; nonpositive denominators excluded.')
    st.subheader('Cash generation'); st.bar_chart(m[['FCF','EBIT']]); st.caption('Statement currency units; FCF = operating cash flow minus absolute capital expenditure.')
    stats=pd.DataFrame({'Observed periods':m.count(),'Mean':m.mean(),'Median':m.median(),'Standard deviation':m.std(),'Minimum':m.min(),'Maximum':m.max()}); st.subheader('Persistence and stability'); st.dataframe(stats,use_container_width=True); st.caption('Ratios in this table are decimals. Standard deviation requires at least two observations. No missing values are imputed.')
    st.subheader('Normalized earning power'); st.caption('Average historical numerator divided by current valuation denominator. Verify currencies and share class coverage before use.')
    confirmed=st.checkbox('I verified market capitalization and statement currency consistency',key='franchise_currency')
    if confirmed:
        market=st.number_input('Current market capitalization (statement currency units)',min_value=0.,value=float(cap) if pd.notna(cap) and np.isfinite(cap) and cap>0 else 0.,key='franchise_cap_'+symbol)
        latest=h.sort_index().iloc[-1]; ev=market+latest.get('debt',np.nan)-latest.get('cash',np.nan)
        rows=[]
        for label,k,den in [('Normalized earnings yield','Net income',market),('Normalized EBIT yield','EBIT',ev),('Normalized FCF yield','FCF',ev)]:
            count=m[k].count(); avg=m[k].mean() if count>=3 else np.nan; rows.append({'Metric':label,'Periods':count,'Average numerator':avg,'Denominator':den,'Yield':fmt(avg/den) if pd.notna(den) and den>0 else 'N/A'})
        st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True); st.caption('At least three observations required for normalized yields. Enterprise value is a simplified proxy using latest annual debt and cash; not point-in-time historical valuation.')
    st.subheader('Annual observations'); st.dataframe(m,use_container_width=True); st.download_button('Download franchise research',m.to_csv(),f'{symbol}_franchise.csv')
