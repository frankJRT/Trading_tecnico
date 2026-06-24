import numpy as np
import pandas as pd

from app.config import VALUATION_WEIGHTS
from app.data import get_fundamental_metrics, safe_float


def get_sector_valuation(ticker, peers):
    all_tickers = [ticker] + peers
    rows = []

    for item in all_tickers:
        try:
            rows.append(get_fundamental_metrics(item))
        except Exception as exc:
            print(f"Error obteniendo metricas de {item}: {exc}")

    if not rows or not any(row["ticker"] == ticker for row in rows):
        raise ValueError("No se pudieron obtener metricas del ticker principal.")

    df = pd.DataFrame(rows)
    numeric_cols = list(VALUATION_WEIGHTS)

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    main = df[df["ticker"] == ticker].iloc[0]
    peers_df = df[df["ticker"] != ticker].copy()
    peer_notes = analyze_peer_quality(main, peers_df)
    comparison = []

    for metric in numeric_cols:
        stock_value = safe_float(main[metric])
        peer_values = peers_df[metric].map(safe_float)
        valid_peer_values = peer_values[(peer_values > 0) & peer_values.notna()]
        sector_value = valid_peer_values.median() if not valid_peer_values.empty else np.nan

        status, relative_difference, reason = classify_valuation_metric(stock_value, sector_value)
        direction_score = {
            "Barata vs sector": 1,
            "En rango sector": 0,
            "Cara vs sector": -1,
        }.get(status, 0)
        weight = VALUATION_WEIGHTS[metric]

        comparison.append(
            {
                "metric": metric,
                "stock_value": stock_value,
                "sector_median": sector_value,
                "relative_difference": relative_difference,
                "status": status,
                "weight": weight,
                "score_contribution": direction_score * weight,
                "valid_peer_count": int(valid_peer_values.count()),
                "reason": reason,
            }
        )

    return df, pd.DataFrame(comparison), peer_notes


def classify_valuation_metric(stock_value, sector_value):
    if pd.isna(stock_value) or stock_value <= 0:
        return "Sin datos suficientes", np.nan, "Multiplo principal negativo, cero o ausente"
    if pd.isna(sector_value) or sector_value <= 0:
        return "Sin datos suficientes", np.nan, "Peers sin multiplos positivos comparables"

    relative_difference = (stock_value / sector_value) - 1

    if relative_difference <= -0.20:
        return "Barata vs sector", relative_difference, "Descuento mayor o igual a 20%"
    if relative_difference >= 0.20:
        return "Cara vs sector", relative_difference, "Prima mayor o igual a 20%"
    return "En rango sector", relative_difference, "Dentro de +/-20% vs mediana"


def analyze_peer_quality(main, peers_df):
    if peers_df.empty:
        return {
            "same_sector_count": 0,
            "same_industry_count": 0,
            "total_peers": 0,
            "message": "No hay peers configurados.",
        }

    same_sector = peers_df["sector"].eq(main["sector"]).sum() if "sector" in peers_df else 0
    same_industry = peers_df["industry"].eq(main["industry"]).sum() if "industry" in peers_df else 0
    total = len(peers_df)

    if same_industry >= max(1, total // 2):
        message = "La muestra de peers luce razonablemente alineada por industria."
    elif same_sector >= max(1, total // 2):
        message = "Los peers comparten sector, pero no todos comparten industria."
    else:
        message = "Revisar peers: la mezcla sector/industria puede sesgar la valuacion."

    return {
        "same_sector_count": int(same_sector),
        "same_industry_count": int(same_industry),
        "total_peers": int(total),
        "message": message,
    }


def score_valuation(comparison_df):
    valid = comparison_df[
        comparison_df["status"].isin(["Barata vs sector", "En rango sector", "Cara vs sector"])
    ]

    if valid.empty:
        return 0.0, "Sin datos suficientes"

    score = valid["score_contribution"].sum()

    if score >= 1.75:
        return score, "Barata"
    if score <= -1.75:
        return score, "Cara"
    return score, "Razonable"
