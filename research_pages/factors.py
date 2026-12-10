from chart_style import show, trend, bars, COLORS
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
        st.caption('Compare companies using financial measures. Higher scores rank better. Companies with missing required figures are excluded. Currency differences may affect comparisons.')
        defaults=[30,25,25,20]
        weights={}
        for col,(g,metrics),default in zip(st.columns(2)*2,FACTOR_GROUPS.items(),defaults):
            with col:
                weights[g]=st.slider(g,0,100,default,5,key='weight_'+g)
                st.caption(' · '.join(metrics))
        total=sum(weights.values()); st.metric('Total factor weight',f'{total}%')
        st.caption('Financial strength measures debt and cash generation here, not the Piotroski or Altman scores. Insider trading data is not included. The starting weights are examples, not a proven strategy.')
        if total!=100: st.warning('Adjust weights to total 100%.')
        else:
            z,coverage=weighted_factors(x,weights)
            st.divider()
            st.subheader('Company rankings')
            a,b,c=st.columns(3); a.metric('Eligible records',len(z)); b.metric('Excluded records',len(x)-len(z)); c.metric('Coverage',f'{len(z)/len(x):.1%}' if len(x) else 'N/A')
            with st.expander('Data coverage by metric'):
                st.dataframe(coverage.to_frame(),use_container_width=True)
            if z.empty: st.info('No complete records for these factors.')
            else:
                active=[g for g,w in weights.items() if w>0]
                cols=['Weighted rank','ticker','name','sector','Weighted score']+[g+' score' for g in active]
                st.dataframe(z[cols],hide_index=True,use_container_width=True,column_config={k:st.column_config.NumberColumn(format='%.2f') for k in cols[4:]})
                st.download_button('Download full ranking and contributions',z.to_csv(index=False),'weighted_factors.csv')
                st.divider()
                st.subheader('Understand a company score')
                symbol=st.selectbox('Inspect company score',z.ticker.unique())
                r=z[z.ticker==symbol].iloc[0]
                detail=pd.DataFrame({'Factor':active,'Contribution':[r[g+' contribution'] for g in active],'Maximum points':[weights[g] for g in active]})
                show(px.bar(detail,y='Factor',x='Contribution',orientation='h',text_auto='.1f',color_discrete_sequence=['#17664e']),350)
                st.dataframe(detail,hide_index=True,use_container_width=True)
    else:
        directions={'GPA':True,'BM':True,'STA':False,'Scaled_NOA':False,'Earnings yield':True,'Gross profits yield':True,'Cash flow yield':True,'ROA ending':True,'ROE ending':True,'Debt/equity':False,'Cash flow/assets':True}
        selected=st.multiselect('Factors',list(directions),default=['GPA','BM','STA']); st.caption('Each selected measure counts equally. Companies need all selected figures to qualify. Cash flow yield uses cash from operations before capital spending.')
        if selected:
            z=composite(x,{k:directions[k] for k in selected}); st.metric('Eligible records',len(z)); table(z,['Composite rank','ticker','name']+selected,'factors')
