# Quant Research Terminal
Fresh Streamlit project. Upload the contents of this folder to the root of the new repository (including .streamlit/config.toml). Deploy branch main, entry point app.py. Local: pip install -r requirements.txt; streamlit run app.py.

Snapshot data is reused unchanged. BUY uses GPA and BM percentile ranks; SELL uses STA and SNOA percentile thresholds. Factor ranks use complete cases. Live Yahoo data may be unavailable. Options payoff is per share, long only. Portfolio is allocation only. No Class 9 case. Backtesting, full-universe refresh, insider signals, Greeks and portfolio risk are not implemented. Currency consistency is not verified. Syntax and offline ranking checks only; live deployment not tested.
