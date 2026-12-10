from chart_style import show, trend, bars, COLORS
import streamlit as st
import pandas as pd
from backtest_engine import backtest

def render(d,x,history,prices,table,page):
    st.header('Historical strategy backtesting')
    st.caption('Independent annual factor strategy | User-supplied point-in-time data')
    st.warning('The saved company list is not enough to test past performance. Upload historical scores and adjusted prices, including companies that stopped trading, to avoid overstating results.')
    a,b=st.columns(2)
    a.download_button('Factor CSV template','ticker,period_end,available_date,score\n','factor_template.csv')
    b.download_button('Price CSV template','date,SPY,TICKER1,TICKER2\n','price_template.csv')
    factors=a.file_uploader('Historical factor scores',type='csv')
    quotes=b.file_uploader('Daily adjusted prices',type='csv')
    a,b,c=st.columns(3)
    count=a.number_input('Number of holdings',1,100,10)
    benchmark=b.text_input('Benchmark column','SPY')
    cost=c.number_input('Cost per traded notional (bps)',0,1000,10)
    st.caption('Each July, the model buys the highest-ranked stocks in equal amounts and holds them until the next July. It only uses scores available before the trade and at least six months after the reporting period. Trading costs apply to purchases and sales. The model does not sell everything at the end.')
    confirmed=st.checkbox('I verified point-in-time availability, daily total-return-adjusted prices, common currency and historical universe coverage.')
    if st.button('Run historical backtest',disabled=not(factors and quotes and confirmed)):
        try:
            f=pd.read_csv(factors); p=pd.read_csv(quotes,index_col='date')
            wealth,dd,stats,trades=backtest(f,p,benchmark,count,cost)
            st.subheader('Growth of one currency unit')
            trend(wealth,ylabel='Growth of one currency unit')
            st.subheader('Drawdown')
            trend(dd,percent=True,ylabel='Decline from peak')
            st.dataframe(stats.style.format({c:'{:.2%}' if c!='Sharpe (zero RF)' else '{:.2f}' for c in stats.columns}))
            st.subheader('Formation and turnover history')
            st.dataframe(trades,hide_index=True)
            st.download_button('Download performance',wealth.to_csv(),'backtest_performance.csv')
            st.download_button('Download formation history',trades.to_csv(index=False),'backtest_formations.csv')
        except Exception as e:
            st.error(f'Backtest unavailable: {e}')
