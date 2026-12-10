import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

class AppSmokeTests(unittest.TestCase):
    def test_navigation(self):
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py'),default_timeout=60).run()
        self.assertFalse(app.exception, str(app.exception))
        for page in ['BUY screener','SELL screener','Factor lab','Fundamental screener','Company research','Valuation lab','Franchise quality','Ownership signals','Portfolio','Backtesting','Options research','Overview']:
            with self.subTest(page=page):
                app.sidebar.radio(key='nav').set_value(page).run()
                self.assertFalse(app.exception,str(app.exception))

if __name__=='__main__':
    unittest.main()
