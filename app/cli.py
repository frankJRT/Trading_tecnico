import argparse

from app.config import (
    DEFAULT_CAPITAL,
    DEFAULT_OUTPUT,
    DEFAULT_PEERS,
    DEFAULT_PERIOD,
    DEFAULT_RISK_PCT,
    DEFAULT_SECTOR_ETF,
    DEFAULT_TICKER,
)


def parse_args():
    parser = argparse.ArgumentParser(description="Analisis tecnico, valuacion relativa y dashboard.")
    parser.add_argument("--ticker", default=DEFAULT_TICKER, help="Ticker principal")
    parser.add_argument("--peers", default=DEFAULT_PEERS, help="Peers separados por coma")
    parser.add_argument("--sector-etf", default=DEFAULT_SECTOR_ETF, help="ETF sectorial")
    parser.add_argument("--period", default=DEFAULT_PERIOD, help="Periodo de yfinance, ejemplo: 1y, 2y, 5y")
    parser.add_argument("--capital", type=float, default=DEFAULT_CAPITAL, help="Capital de referencia")
    parser.add_argument("--risk-pct", type=float, default=DEFAULT_RISK_PCT, help="Riesgo porcentual por operacion")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Ruta del dashboard HTML")
    parser.add_argument("--no-dashboard", action="store_true", help="No generar dashboard HTML")
    return parser.parse_args()


def parse_peers(peers_text):
    return [item.strip() for item in peers_text.split(",") if item.strip()]
