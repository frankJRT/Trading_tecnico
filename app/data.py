import math
import os
import warnings
from pathlib import Path

import numpy as np
import pandas as pd


for proxy_var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
    if os.environ.get(proxy_var) == "http://127.0.0.1:9":
        os.environ.pop(proxy_var, None)

import yfinance as yf
from yfinance import cache as yf_cache


YFINANCE_CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "yfinance"
YFINANCE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
yf_cache.set_cache_location(str(YFINANCE_CACHE_DIR))

warnings.filterwarnings("ignore", category=FutureWarning, message=".*ChainedAssignmentError.*")
warnings.filterwarnings("ignore", category=FutureWarning, message=".*Downcasting object dtype arrays.*")


def flatten_columns(data):
    if isinstance(data.columns, pd.MultiIndex):
        data = data.copy()
        data.columns = data.columns.get_level_values(0)
    return data


def safe_float(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return np.nan
    return value if math.isfinite(value) else np.nan


def download_prices(ticker, period, interval="1d"):
    data = yf.download(
        ticker,
        period=period,
        interval=interval,
        auto_adjust=True,
        progress=False,
    )

    if data.empty:
        raise ValueError(f"No se pudo descargar informacion para {ticker}")

    return flatten_columns(data)


def get_fundamental_metrics(ticker):
    stock = yf.Ticker(ticker)
    info = stock.info or {}

    return {
        "ticker": ticker,
        "trailing_pe": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "price_to_sales": info.get("priceToSalesTrailing12Months"),
        "price_to_book": info.get("priceToBook"),
        "ev_to_ebitda": info.get("enterpriseToEbitda"),
        "market_cap": info.get("marketCap"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
    }
