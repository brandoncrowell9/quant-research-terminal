from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import yfinance as yf
from financial_engine import enrich, composite, annual_metrics, weighted_factors, FACTOR_GROUPS
from history import fetch_history



def render(d, x, history, prices, table, page):
    st.header(page)
    st.caption('Find profitable, inexpensive companies.' if page.startswith('BUY') else 'Find companies with unusually high accounting accruals. These are warning signs, not proof of wrongdoing.')
    st.subheader('Screening settings')
    if page.startswith('BUY'):
        a=st.slider('Minimum GPA percentile',50,95,70); b=st.slider('Minimum book-to-market percentile',50,95,70)
        z=x.dropna(subset=['GPA','BM']).copy(); z['GPA rank']=z.GPA.rank(pct=True); z['BM rank']=z.BM.rank(pct=True); z['Score']=(z['GPA rank']+z['BM rank'])/2
        z=z[(z['GPA rank']>=a/100)&(z['BM rank']>=b/100)].sort_values('Score',ascending=False); cols=['ticker','name','sector','GPA','BM','Score']
    else:
        a=st.slider('STA threshold percentile',50,95,80); b=st.slider('SNOA threshold percentile',50,95,80); n=st.slider('Minimum flags',1,2,2)
        z=x.dropna(subset=['STA','Scaled_NOA']).copy(); z['Flags']=(z.STA>=z.STA.quantile(a/100)).astype(int)+(z.Scaled_NOA>=z.Scaled_NOA.quantile(b/100)).astype(int); z=z[z.Flags>=n].sort_values(['Flags','STA'],ascending=False); cols=['ticker','name','sector','STA','Scaled_NOA','Flags']
    st.divider()
    st.subheader('Screening results')
    st.metric('Candidates',len(z)); table(z,cols,page)
    if not z.empty:
        st.subheader('Explore a company')
        symbol = st.selectbox('Research a candidate', z.ticker.unique())
        def open_company():
            st.session_state['research_ticker'] = symbol
            st.session_state['nav'] = 'Company research'
        st.button('Open company research', on_click=open_company, use_container_width=True)
