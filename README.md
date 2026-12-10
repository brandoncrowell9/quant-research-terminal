# Quant Research Terminal
Fresh Streamlit project. Upload the contents of this folder to the root of the new repository (including .streamlit/config.toml). Deploy branch main, entry point app.py. Local: pip install -r requirements.txt; streamlit run app.py.

Snapshot data is reused unchanged. BUY uses GPA and BM percentile ranks; SELL uses STA and SNOA percentile thresholds. Factor ranks use complete cases. Live Yahoo data may be unavailable. Options payoff is per share, long only. Portfolio is allocation only. No Class 9 case. Backtesting, full-universe refresh, insider signals, Greeks and portfolio risk are not implemented. Currency consistency is not verified. Syntax and offline ranking checks only; live deployment not tested.


## Research workspace
Run `streamlit run app.py` after installing requirements. Individual views live in `research_pages/`. Run `python -m unittest discover -s tests -v` for deterministic engine checks. Historical backtesting requires user-supplied point-in-time scores and daily adjusted prices; the bundled snapshot cannot establish historical returns. Automatic options chains are paused; theoretical and CSV modes remain. Financial data and market prices may be missing or stale. No strategy is a trade recommendation.
