from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import yfinance as yf
from financial_engine import enrich, composite, annual_metrics, weighted_factors, FACTOR_GROUPS
from history import fetch_history



def render(d, x, history, prices, table, page):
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
