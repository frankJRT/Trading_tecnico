import html
import json
from pathlib import Path

import numpy as np
import pandas as pd


def fmt_number(value, decimals=2, suffix=""):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value):,.{decimals}f}{suffix}"


def fmt_pct(value, decimals=1):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value) * 100:,.{decimals}f}%"


def normalize_points(values, width, height, pad=18):
    series = pd.Series(values).replace([np.inf, -np.inf], np.nan).dropna()
    if series.empty:
        return "", 0, 1

    y_min = float(series.min())
    y_max = float(series.max())
    if y_min == y_max:
        y_min *= 0.98
        y_max *= 1.02

    usable_w = width - (pad * 2)
    usable_h = height - (pad * 2)
    points = []

    for idx, value in enumerate(series):
        x = pad + (idx / max(len(series) - 1, 1)) * usable_w
        y = pad + (1 - ((value - y_min) / (y_max - y_min))) * usable_h
        points.append(f"{x:.1f},{y:.1f}")

    return " ".join(points), y_min, y_max


def svg_line_chart(series_map, width=920, height=320):
    colors = ["#38bdf8", "#f97316", "#22c55e", "#a78bfa", "#facc15"]
    all_values = []
    for values in series_map.values():
        all_values.extend(pd.Series(values).dropna().tolist())

    _, y_min, y_max = normalize_points(all_values, width, height)
    bg = f'<rect x="0" y="0" width="{width}" height="{height}" rx="8" fill="#0f172a"/>'
    grid = "\n".join(
        f'<line x1="18" x2="{width - 18}" y1="{18 + i * ((height - 36) / 4):.1f}" y2="{18 + i * ((height - 36) / 4):.1f}" stroke="#263244" stroke-width="1"/>'
        for i in range(5)
    )
    lines = []
    legend = []

    for idx, (name, values) in enumerate(series_map.items()):
        points, _, _ = normalize_points(values, width, height)
        if not points:
            continue
        color = colors[idx % len(colors)]
        lines.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        legend.append(f'<span><i style="background:{color}"></i>{html.escape(name)}</span>')

    labels = (
        f'<text x="22" y="30" fill="#94a3b8" font-size="12">{fmt_number(y_max)}</text>'
        f'<text x="22" y="{height - 12}" fill="#94a3b8" font-size="12">{fmt_number(y_min)}</text>'
    )

    return (
        '<div class="chart-wrap">'
        f'<svg viewBox="0 0 {width} {height}" role="img">{bg}{grid}{labels}{"".join(lines)}</svg>'
        f'<div class="legend">{"".join(legend)}</div>'
        "</div>"
    )


def svg_bar_chart(labels, values, width=920, height=280):
    clean_values = [0 if pd.isna(v) else float(v) for v in values]
    max_abs = max([abs(v) for v in clean_values] + [1])
    baseline = height / 2
    bar_area = width - 80
    slot = bar_area / max(len(labels), 1)
    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="8" fill="#0f172a"/>',
        f'<line x1="40" x2="{width - 20}" y1="{baseline}" y2="{baseline}" stroke="#475569" stroke-width="1"/>',
    ]

    for idx, (label, value) in enumerate(zip(labels, clean_values)):
        bar_h = (abs(value) / max_abs) * ((height - 80) / 2)
        x = 50 + idx * slot
        y = baseline - bar_h if value >= 0 else baseline
        color = "#22c55e" if value < 0 else "#ef4444" if value > 0 else "#94a3b8"
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{slot * 0.55:.1f}" height="{bar_h:.1f}" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 34}" fill="#cbd5e1" font-size="11">{html.escape(label[:12])}</text>')
        parts.append(f'<text x="{x:.1f}" y="{height - 18}" fill="#94a3b8" font-size="11">{fmt_pct(value, 0)}</text>')

    parts.append("</svg>")
    return '<div class="chart-wrap">' + "".join(parts) + "</div>"


def dataframe_table(df, percent_cols=None):
    percent_cols = set(percent_cols or [])
    rows = []
    cols = list(df.columns)

    for _, row in df.iterrows():
        cells = []
        for col in cols:
            value = row[col]
            if col in percent_cols:
                text = fmt_pct(value)
            elif isinstance(value, (float, np.floating)):
                text = fmt_number(value)
            else:
                text = "N/A" if pd.isna(value) else str(value)
            cells.append(f"<td>{html.escape(text)}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")

    header = "".join(f"<th>{html.escape(str(col))}</th>" for col in cols)
    return f'<div class="table-scroll"><table><thead><tr>{header}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def create_dashboard_html(report, sector_df, comparison_df, price_data, rs_df, backtest, output_path):
    recent = price_data.tail(252)
    price_chart = svg_line_chart(
        {
            "Close": recent["Close"],
            "EMA 20": recent["EMA_20"],
            "EMA 50": recent["EMA_50"],
            "EMA 200": recent["EMA_200"],
        }
    )

    equity = backtest["equity_curve"].dropna().tail(252)
    equity_chart = svg_line_chart(
        {
            "Estrategia": equity["STRATEGY_EQUITY"],
            "Buy & hold": equity["BUY_HOLD_EQUITY"],
        }
    )

    if rs_df is not None and not rs_df.empty:
        rs_recent = rs_df.tail(252)
        rs_chart = svg_line_chart(
            {
                "Fuerza relativa": rs_recent["relative_strength"],
                "RS EMA 50": rs_recent["rs_ema_50"],
            }
        )
    else:
        rs_chart = '<p class="empty">No hay ETF sectorial configurado.</p>'

    valuation_bar = svg_bar_chart(
        comparison_df["metric"].tolist(),
        comparison_df["relative_difference"].tolist(),
    )

    risk = report["risk_plan"]
    bt = report["backtest_summary"]
    peer_notes = report["peer_notes"]

    html_content = f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Dashboard {html.escape(report["ticker"])}</title>
  <style>
    :root {{
      --bg: #050816;
      --panel: #0f172a;
      --text: #e5e7eb;
      --muted: #94a3b8;
      --line: #263244;
      --blue: #38bdf8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Arial, Helvetica, sans-serif;
      letter-spacing: 0;
    }}
    header {{
      background: #0b1020;
      border-bottom: 1px solid var(--line);
      padding: 22px clamp(16px, 4vw, 48px);
    }}
    main {{
      padding: 24px clamp(16px, 4vw, 48px) 48px;
      max-width: 1280px;
      margin: 0 auto;
    }}
    h1 {{ margin: 0; font-size: clamp(28px, 4vw, 44px); }}
    h2 {{ margin: 0 0 12px; font-size: 19px; }}
    p {{ line-height: 1.5; }}
    .subhead {{ color: var(--muted); margin: 6px 0 0; }}
    .status-band {{
      display: grid;
      grid-template-columns: 1.2fr 2fr;
      gap: 18px;
      align-items: stretch;
      margin-bottom: 22px;
    }}
    .signal {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-left: 6px solid var(--blue);
      border-radius: 8px;
      padding: 18px;
    }}
    .signal strong {{ display: block; font-size: 24px; margin-bottom: 8px; }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(4, minmax(140px, 1fr));
      gap: 12px;
    }}
    .metric {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      min-height: 88px;
    }}
    .metric span {{ color: var(--muted); font-size: 12px; text-transform: uppercase; }}
    .metric strong {{ display: block; margin-top: 8px; font-size: 22px; overflow-wrap: anywhere; }}
    section {{
      margin-top: 24px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
    }}
    .grid-2 {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 18px;
    }}
    .chart-wrap svg {{
      width: 100%;
      height: auto;
      display: block;
      border: 1px solid var(--line);
      border-radius: 8px;
    }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      margin-top: 10px;
      color: var(--muted);
      font-size: 13px;
    }}
    .legend i {{
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 999px;
      margin-right: 6px;
    }}
    .table-scroll {{ overflow-x: auto; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th, td {{
      border-bottom: 1px solid var(--line);
      padding: 9px 8px;
      text-align: left;
      white-space: nowrap;
    }}
    th {{ color: var(--muted); font-weight: 700; }}
    .notes {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
      margin-top: 12px;
    }}
    .pill {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      background: #111827;
    }}
    .empty {{ color: var(--muted); }}
    @media (max-width: 900px) {{
      .status-band, .grid-2 {{ grid-template-columns: 1fr; }}
      .metrics {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .notes {{ grid-template-columns: 1fr; }}
    }}
    @media (max-width: 520px) {{
      .metrics {{ grid-template-columns: 1fr; }}
      section {{ padding: 14px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>{html.escape(report["ticker"])} dashboard</h1>
    <p class="subhead">Analisis tecnico, valuacion relativa, fuerza relativa, riesgo y backtest.</p>
  </header>
  <main>
    <div class="status-band">
      <div class="signal">
        <strong>{html.escape(report["final_signal"])}</strong>
        <p>{html.escape(report["explanation"])}</p>
      </div>
      <div class="metrics">
        <div class="metric"><span>Precio</span><strong>{fmt_number(report["price"])}</strong></div>
        <div class="metric"><span>Tecnico</span><strong>{html.escape(report["technical_status"])}</strong></div>
        <div class="metric"><span>Valuacion</span><strong>{html.escape(report["valuation_status"])}</strong></div>
        <div class="metric"><span>Fuerza relativa</span><strong>{html.escape(report["relative_strength_status"])}</strong></div>
      </div>
    </div>

    <section>
      <h2>Precio y medias</h2>
      {price_chart}
    </section>

    <div class="grid-2">
      <section>
        <h2>Fuerza relativa</h2>
        {rs_chart}
      </section>
      <section>
        <h2>Valuacion vs peers</h2>
        {valuation_bar}
      </section>
    </div>

    <section>
      <h2>Plan de riesgo</h2>
      <div class="metrics">
        <div class="metric"><span>Stop loss</span><strong>{fmt_number(risk["stop_loss"])}</strong></div>
        <div class="metric"><span>Take profit</span><strong>{fmt_number(risk["take_profit"])}</strong></div>
        <div class="metric"><span>Acciones sugeridas</span><strong>{risk["shares"]}</strong></div>
        <div class="metric"><span>Valor posicion</span><strong>{fmt_number(risk["position_value"])}</strong></div>
      </div>
    </section>

    <section>
      <h2>Backtest tecnico</h2>
      <div class="metrics">
        <div class="metric"><span>Retorno estrategia</span><strong>{fmt_pct(bt["strategy_total_return"])}</strong></div>
        <div class="metric"><span>Buy & hold</span><strong>{fmt_pct(bt["buy_hold_total_return"])}</strong></div>
        <div class="metric"><span>Max drawdown</span><strong>{fmt_pct(bt["max_drawdown"])}</strong></div>
        <div class="metric"><span>Profit factor</span><strong>{fmt_number(bt["profit_factor"])}</strong></div>
      </div>
      <div style="margin-top:16px">{equity_chart}</div>
      <h2 style="margin-top:18px">Retornos posteriores a senales</h2>
      {dataframe_table(backtest["events"], percent_cols=["avg_return", "median_return", "win_rate"])}
    </section>

    <section>
      <h2>Detalle de valuacion</h2>
      {dataframe_table(comparison_df, percent_cols=["relative_difference"])}
      <div class="notes">
        <div class="pill"><strong>Peers sector</strong><p>{peer_notes["same_sector_count"]} de {peer_notes["total_peers"]}</p></div>
        <div class="pill"><strong>Peers industria</strong><p>{peer_notes["same_industry_count"]} de {peer_notes["total_peers"]}</p></div>
        <div class="pill"><strong>Lectura</strong><p>{html.escape(peer_notes["message"])}</p></div>
      </div>
    </section>

    <section>
      <h2>Fundamentales descargados</h2>
      {dataframe_table(sector_df)}
    </section>
  </main>
  <script type="application/json" id="report-data">{html.escape(json.dumps(report, default=str))}</script>
</body>
</html>
"""

    output = Path(output_path)
    output.write_text(html_content, encoding="utf-8")
    return output
