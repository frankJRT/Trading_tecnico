import numpy as np
import pandas as pd

from app.data import safe_float


def build_risk_plan(technical, capital, risk_pct):
    close = safe_float(technical["close"])
    atr = safe_float(technical["atr14"])
    risk_amount = capital * (risk_pct / 100)

    if pd.isna(close) or pd.isna(atr) or atr <= 0:
        return {
            "stop_loss": np.nan,
            "take_profit": np.nan,
            "risk_per_share": np.nan,
            "shares": 0,
            "position_value": 0.0,
            "risk_amount": risk_amount,
            "risk_reward": np.nan,
        }

    stop_loss = close - (2 * atr)
    take_profit = close + (3 * atr)
    risk_per_share = close - stop_loss
    shares = int(risk_amount // risk_per_share) if risk_per_share > 0 else 0

    return {
        "stop_loss": stop_loss,
        "take_profit": take_profit,
        "risk_per_share": risk_per_share,
        "shares": shares,
        "position_value": shares * close,
        "risk_amount": risk_amount,
        "risk_reward": (take_profit - close) / risk_per_share if risk_per_share > 0 else np.nan,
    }
