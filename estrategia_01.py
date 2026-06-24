from app.cli import parse_args, parse_peers
from app.dashboard import create_dashboard_html
from app.reporting import print_report
from app.strategy import StockTechnicalValuationStrategy


def main():
    args = parse_args()
    peers = parse_peers(args.peers)

    strategy = StockTechnicalValuationStrategy(
        ticker=args.ticker,
        peers=peers,
        sector_etf=args.sector_etf,
        period=args.period,
        capital=args.capital,
        risk_pct=args.risk_pct,
    )

    report, sector_df, comparison_df, price_data, rs_df, backtest = strategy.run()
    print_report(report, sector_df, comparison_df, backtest)

    if not args.no_dashboard:
        output = create_dashboard_html(
            report=report,
            sector_df=sector_df,
            comparison_df=comparison_df,
            price_data=price_data,
            rs_df=rs_df,
            backtest=backtest,
            output_path=args.output,
        )
        print(f"\nDashboard generado: {output.resolve()}")


if __name__ == "__main__":
    main()
