import math
import pandas as pd
import plotly.express as px


def dcf(fcf, growth, discount, terminal, years, debt, cash, shares):
    """FCFE proxy: discount equity cash flow at cost of equity; no debt bridge."""
    if not all(math.isfinite(v) for v in (fcf,growth,discount,terminal,debt,cash,shares)) or fcf<=0 or shares<=0 or discount<=terminal or discount<=0 or growth<=-1 or terminal<=-1 or years<1:
        raise ValueError('Positive cash flow and shares, valid growth, and discount above terminal growth required.')
    flows=[fcf*(1+growth)**i for i in range(1,years+1)]
    pv=[v/(1+discount)**i for i,v in enumerate(flows,1)]
    tv=flows[-1]*(1+terminal)/(discount-terminal)/(1+discount)**years
    equity=sum(pv)+tv
    return equity/shares, tv/equity, pd.DataFrame({'Year':range(1,years+1),'Projected cash flow':flows,'Present value':pv})


def render(st,d,history):
    import yfinance as yf
    st.header('Valuation lab')
    st.caption('Equity cash-flow DCF · scenario analysis · sensitivity analysis')
    symbols=sorted(d.ticker.dropna().unique())
    symbol=st.selectbox('Company',symbols,index=symbols.index(st.session_state.get('research_ticker')) if st.session_state.get('research_ticker') in symbols else 0,key='valuation_ticker')
    st.session_state['research_ticker']=symbol
    row=d[d.ticker==symbol].iloc[0]
    st.subheader(str(row['name']))
    if row.get('sector') in ('Financial Services','Financials','Real Estate'):
        st.warning('This cash-flow model is generally unsuitable for banks, insurers and REITs. Consider sector-specific valuation instead.')
    st.info('Operating cash flow less capital expenditure is used as a simplified equity cash-flow proxy, assuming zero net borrowing and interest already included in operating cash flow. Discount at cost of equity, not WACC. No separate cash/debt adjustment is made.')
    if st.button('Retrieve annual cash flows and market inputs'):
        try:
            h,_=history(symbol); info=yf.Ticker(symbol).info
            if h.empty or not {'cfo','capex'}.issubset(h.columns): raise ValueError('Annual cash flow or capital expenditure missing.')
            f=(h['cfo']-h['capex'].abs()).dropna()
            if f.empty: raise ValueError('No complete annual cash flow observations.')
            st.session_state['valuation_source']=(symbol,f,info.get('sharesOutstanding'),info.get('currentPrice') or info.get('regularMarketPrice'),info.get('financialCurrency'),info.get('currency'))
        except Exception as e:
            st.session_state.pop('valuation_source',None); st.error(f'Retrieval failed: {e}. Manual inputs remain available.')
    source=st.session_state.get('valuation_source')
    if source and source[0]==symbol:
        _,f,shares,price,fc,pc=source
        st.caption(f'Latest complete fiscal period: {f.index[-1].date()} · Financial currency: {fc or "unknown"} · Quote currency: {pc or "unknown"}')
        st.bar_chart(f.rename('Annual free cash flow'))
        basis=st.radio('Cash flow basis',['Latest annual','Mean of up to 3 annual observations'],horizontal=True)
        base=float(f.iloc[-1] if basis=='Latest annual' else f.tail(3).mean())/1e6
        if not fc or not pc or fc!=pc or pc in ('GBp','GBX','ZAc','ILA'):
            st.warning('Currency or quote units not verified. Convert financial and market inputs to the same currency and share basis manually.'); price=None; shares=None
    else:
        base=0.; shares=None; price=None
        st.caption('No retrieved inputs. Enter verified financial data manually; no sample figures are substituted.')
    with st.form('valuation_inputs'):
        a,b,c=st.columns(3)
        fcf=a.number_input('Annual equity cash flow (millions)',value=base,format='%.3f')
        sh=b.number_input('Shares outstanding (millions)',min_value=0.,value=float(shares or 0)/1e6,format='%.3f')
        market=c.number_input('Observed price per share',min_value=0.,value=float(price or 0),format='%.4f')
        a,b,c=st.columns(3)
        growth=a.number_input('Annual growth (%)',-90.,100.,5.)/100
        rate=b.number_input('Cost of equity (%)',0.1,100.,10.)/100
        terminal=c.number_input('Terminal growth (%)',-10.,15.,2.)/100
        years=st.slider('Forecast years',3,10,5)
        confirmed=st.checkbox('I verified the cash flow, share count and price use consistent currency, units and share class.')
        submitted=st.form_submit_button('Calculate valuation')
    if not submitted: return
    if not confirmed: st.warning('Confirm input comparability before calculating.'); return
    try: fair,weight,forecast=dcf(fcf,growth,rate,terminal,years,0,0,sh)
    except ValueError as e: st.error(str(e)); return
    a,b,c=st.columns(3); a.metric('Estimated fair value',f'{fair:,.2f}'); b.metric('Upside / downside',f'{fair/market-1:+.1%}' if market>0 else 'N/A'); c.metric('Margin of safety',f'{1-market/fair:.1%}' if market>0 else 'N/A')
    st.caption(f'Terminal value represents {weight:.1%} of estimated equity value. Results are assumption-sensitive, not price targets.')
    scenarios=[]
    for name,g,r in [('Bear',growth-.03,rate+.02),('Base',growth,rate),('Bull',growth+.03,rate-.02)]:
        try: v=dcf(fcf,g,r,terminal,years,0,0,sh)[0]
        except ValueError: v=None
        scenarios.append({'Scenario':name,'Growth %':g*100,'Cost of equity %':r*100,'Fair value':v})
    st.subheader('Scenario comparison'); st.dataframe(pd.DataFrame(scenarios),hide_index=True); st.plotly_chart(px.bar(pd.DataFrame(scenarios),x='Scenario',y='Fair value'),use_container_width=True)
    st.subheader('Sensitivity: cost of equity vs terminal growth')
    grid={}
    for t in [terminal-.01,terminal-.005,terminal,terminal+.005,terminal+.01]:
        vals=[]
        for r in [rate-.02,rate-.01,rate,rate+.01,rate+.02]:
            try: vals.append(dcf(fcf,growth,r,t,years,0,0,sh)[0])
            except ValueError: vals.append(float('nan'))
        grid[f'{t:.1%}']=vals
    sensitivity=pd.DataFrame(grid,index=[f'{r:.1%}' for r in [rate-.02,rate-.01,rate,rate+.01,rate+.02]])
    st.dataframe(sensitivity.style.format('{:.2f}',na_rep='Invalid'),use_container_width=True)
    st.subheader('Cash flow forecast (millions)'); st.dataframe(forecast,hide_index=True); st.line_chart(forecast.set_index('Year'))
    export=pd.DataFrame(scenarios).assign(ticker=symbol,annual_cash_flow_m=fcf,shares_m=sh,market_price=market,terminal_growth=terminal,forecast_years=years)
    st.download_button('Download valuation scenarios',export.to_csv(index=False),f'{symbol}_valuation.csv')
