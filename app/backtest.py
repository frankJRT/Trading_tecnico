import numpy as np
import pandas as pd


def build_backtest(data, rs_df=None, horizons=(20, 60, 120)):
    bt = data.copy()
    bt["BASE_SIGNAL"] = (
        (bt["Close"] > bt["EMA_200"])
        & (bt["EMA_20"] > bt["EMA_50"])
        & (bt["EMA_200_SLOPE"] > 0)
    )

    if rs_df is not None and not rs_df.empty:
        bt = bt.join(rs_df[["relative_strength", "rs_ema_50"]], how="left")
        bt["RS_OK"] = bt["relative_strength"] > bt["rs_ema_50"]
    else:
        bt["RS_OK"] = True

    bt["ENTRY_SIGNAL"] = bt["BASE_SIGNAL"] & bt["RS_OK"]
    bt["POSITION"] = bt["ENTRY_SIGNAL"].shift(1).fillna(False).astype(int)
    bt["STRATEGY_RETURN"] = bt["POSITION"] * bt["DAILY_RETURN"].fillna(0)
    bt["BUY_HOLD_EQUITY"] = (1 + bt["DAILY_RETURN"].fillna(0)).cumprod()
    bt["STRATEGY_EQUITY"] = (1 + bt["STRATEGY_RETURN"]).cumprod()

    peak = bt["STRATEGY_EQUITY"].cummax()
    drawdown = (bt["STRATEGY_EQUITY"] / peak) - 1

    daily = bt["STRATEGY_RETURN"].dropna()
    gains = daily[daily > 0].sum()
    losses = daily[daily < 0].sum()
    profit_factor = gains / abs(losses) if losses < 0 else np.nan

    event_rows = []
    entry_dates = bt.index[bt["ENTRY_SIGNAL"]]

    for horizon in horizons:
        forward_return = (bt["Close"].shift(-horizon) / bt["Close"]) - 1
        sample = forward_return.loc[entry_dates].dropna()
        event_rows.append(
            {
                "horizon_days": horizon,
                "signal_count": int(sample.count()),
                "avg_return": sample.mean() if not sample.empty else np.nan,
                "median_return": sample.median() if not sample.empty else np.nan,
                "win_rate": (sample > 0).mean() if not sample.empty else np.nan,
            }
        )

    summary = {
        "signal_days": int(bt["ENTRY_SIGNAL"].sum()),
        "exposure_pct": bt["POSITION"].mean(),
        "strategy_total_return": bt["STRATEGY_EQUITY"].iloc[-1] - 1,
        "buy_hold_total_return": bt["BUY_HOLD_EQUITY"].iloc[-1] - 1,
        "max_drawdown": drawdown.min(),
        "profit_factor": profit_factor,
    }

    return {
        "summary": summary,
        "events": pd.DataFrame(event_rows),
        "equity_curve": bt[["BUY_HOLD_EQUITY", "STRATEGY_EQUITY", "ENTRY_SIGNAL"]],
    }
