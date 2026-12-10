import unittest
import numpy as np
import pandas as pd
from financial_engine import ratio, composite, weighted_factors
from portfolio_engine import analyze
from backtest_engine import backtest

class EngineTests(unittest.TestCase):
    def test_ratio(self):
        result=ratio(pd.Series([10,10,10]),pd.Series([2,0,-2]))
        self.assertEqual(result.iloc[0],5)
        self.assertTrue(result.iloc[1:].isna().all())

    def test_rank(self):
        d=pd.DataFrame({'ticker':['A','B','C'],'score':[1,2,np.inf]})
        self.assertEqual(composite(d,{'score':True}).ticker.tolist(),['B','A'])

    def test_portfolio(self):
        dates=pd.date_range('2020-01-01',periods=40)
        p=pd.DataFrame({'A':np.linspace(100,120,40),'B':np.linspace(100,110,40)},index=dates)
        wealth,dd,stats,corr=analyze(p,[.5,.5])
        self.assertAlmostEqual(wealth.iloc[-1,0],wealth.iloc[-1,1])
        self.assertAlmostEqual(dd.min().min(),0)

    def test_backtest(self):
        dates=pd.bdate_range('2020-07-01','2021-07-01')
        p=pd.DataFrame({'A':np.linspace(100,120,len(dates)),'SPY':np.linspace(100,110,len(dates))},index=dates)
        f=pd.DataFrame({'ticker':['A'],'period_end':['2019-12-30'],'available_date':['2020-03-01'],'score':[1]})
        wealth,dd,stats,trades=backtest(f,p,'SPY',1,10)
        self.assertAlmostEqual(wealth.Strategy.iloc[-1],1.2*.999)
        self.assertAlmostEqual(wealth.Benchmark.iloc[-1],1.1)
        f['available_date']='2020-07-02'
        with self.assertRaises(ValueError): backtest(f,p,'SPY',1,10)

if __name__=='__main__':
    unittest.main()
