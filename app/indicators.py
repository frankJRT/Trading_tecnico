import numpy as np
import pandas as pd

from app.data import download_prices


def add_price_indicators(data):
    data = data.copy()

    data["EMA_20"] = data["Close"].ewm(span=20, adjust=False).mean()
    data["EMA_50"] = data["Close"].ewm(span=50, adjust=False).mean()
    data["EMA_200"] = data["Close"].ewm(span=200, adjust=False).mean()
    data["EMA_200_SLOPE"] = data["EMA_200"].diff(20)

    high_low = data["High"] - data["Low"]
    high_close = (data["High"] - data["Close"].shift(1)).abs()
    low_close = (data["Low"] - data["Close"].shift(1)).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    data["ATR_14"] = true_range.rolling(14).mean()

    data["VOLUME_SMA_20"] = data["Volume"].rolling(20).mean()
    data["VOLUME_RATIO"] = data["Volume"] / data["VOLUME_SMA_20"]
    data["DAILY_RETURN"] = data["Close"].pct_change()

    data["GOLDEN_CROSS"] = (
        (data["EMA_50"] > data["EMA_200"])
        & (data["EMA_50"].shift(1) <= data["EMA_200"].shift(1))
    )
    data["DEATH_CROSS"] = (
        (data["EMA_50"] < data["EMA_200"])
        & (data["EMA_50"].shift(1) >= data["EMA_200"].shift(1))
    )

    return data


def build_relative_strength(ticker, sector_etf, period, price_data=None):
    if not sector_etf:
        return None

    stock = price_data if price_data is not None else download_prices(ticker, period)
    sector = download_prices(sector_etf, period)

    df = pd.DataFrame(
        {
            "stock": stock["Close"],
            "sector": sector["Close"],
        }
    ).dropna()

    if df.empty:
        return None

    df["relative_strength"] = df["stock"] / df["sector"]
    df["rs_ema_50"] = df["relative_strength"].ewm(span=50, adjust=False).mean()
    df["rs_momentum_20"] = df["relative_strength"].pct_change(20)

    df["rs_trend"] = np.select(
        [
            (df["relative_strength"] > df["rs_ema_50"]) & (df["rs_momentum_20"] > 0),
            (df["relative_strength"] < df["rs_ema_50"]) & (df["rs_momentum_20"] < 0),
        ],
        ["Fuerte vs sector", "Debil vs sector"],
        default="Neutral vs sector",
    )

    return df


def analyze_relative_strength(rs_df):
    if rs_df is None or rs_df.empty:
        return {
            "status": "Sin benchmark",
            "score": 0,
            "ratio": np.nan,
            "momentum_20": np.nan,
        }

    latest = rs_df.dropna().iloc[-1]
    status = latest["rs_trend"]
    score = 1 if status == "Fuerte vs sector" else -1 if status == "Debil vs sector" else 0

    return {
        "status": status,
        "score": score,
        "ratio": latest["relative_strength"],
        "momentum_20": latest["rs_momentum_20"],
    }
