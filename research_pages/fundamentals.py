from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import yfinance as yf
from financial_engine import enrich, composite, annual_metrics, weighted_factors, FACTOR_GROUPS
from history import fetch_history



def render(d, x, history, prices, table, page):
    from fundamental_screen import render
    render(st,x,history)
