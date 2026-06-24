import pandas as pd


def print_report(report, sector_df, comparison_df, backtest):
    print("\n==============================")
    print("REPORTE FINAL")
    print("==============================")
    printable = {k: v for k, v in report.items() if k not in {"risk_plan", "peer_notes", "backtest_summary"}}
    for key, value in printable.items():
        print(f"{key}: {value}")

    print("\n==============================")
    print("PLAN DE RIESGO")
    print("==============================")
    for key, value in report["risk_plan"].items():
        print(f"{key}: {value}")

    print("\n==============================")
    print("BACKTEST")
    print("==============================")
    print(pd.Series(report["backtest_summary"]))
    print("\nRetornos posteriores a senales:")
    print(backtest["events"])

    print("\n==============================")
    print("VALUACION DEL SECTOR")
    print("==============================")
    print(sector_df)

    print("\n==============================")
    print("COMPARACION VS SECTOR")
    print("==============================")
    print(comparison_df)
