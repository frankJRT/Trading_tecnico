from app.backtest import build_backtest
from app.data import download_prices
from app.indicators import add_price_indicators, analyze_relative_strength, build_relative_strength
from app.risk import build_risk_plan
from app.signals import final_signal
from app.technical import analyze_technical
from app.valuation import get_sector_valuation, score_valuation


class StockTechnicalValuationStrategy:
    def __init__(
        self,
        ticker,
        peers,
        sector_etf=None,
        period="2y",
        capital=10000,
        risk_pct=1.0,
    ):
        self.ticker = ticker.upper().strip()
        self.peers = [p.upper().strip() for p in peers if p.strip()]
        self.sector_etf = sector_etf.upper().strip() if sector_etf else None
        self.period = period
        self.capital = float(capital)
        self.risk_pct = float(risk_pct)

    def get_price_data(self):
        return add_price_indicators(download_prices(self.ticker, self.period))

    def run(self):
        print(f"\nAnalizando {self.ticker}...\n")

        price_data = self.get_price_data()
        technical = analyze_technical(price_data)

        sector_df, comparison_df, peer_notes = get_sector_valuation(self.ticker, self.peers)
        valuation_score, valuation_status = score_valuation(comparison_df)

        rs_df = build_relative_strength(self.ticker, self.sector_etf, self.period, price_data)
        rs_analysis = analyze_relative_strength(rs_df)
        risk_plan = build_risk_plan(technical, self.capital, self.risk_pct)
        backtest = build_backtest(price_data, rs_df)

        signal, explanation = final_signal(
            technical=technical,
            valuation_status=valuation_status,
            rs_analysis=rs_analysis,
        )

        report = {
            "ticker": self.ticker,
            "price": technical["close"],
            "ema20": technical["ema20"],
            "ema50": technical["ema50"],
            "ema200": technical["ema200"],
            "atr14": technical["atr14"],
            "volume_ratio": technical["volume_ratio"],
            "distance_to_ema200_pct": technical["distance_to_ema200_pct"],
            "technical_score": technical["technical_score"],
            "technical_status": technical["technical_status"],
            "valuation_score": valuation_score,
            "valuation_status": valuation_status,
            "relative_strength_status": rs_analysis["status"],
            "relative_strength_score": rs_analysis["score"],
            "final_signal": signal,
            "explanation": explanation,
            "technical_comments": technical["comments"],
            "risk_plan": risk_plan,
            "peer_notes": peer_notes,
            "backtest_summary": backtest["summary"],
        }

        return report, sector_df, comparison_df, price_data, rs_df, backtest
