import html
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from app.config import DEFAULT_CAPITAL, DEFAULT_PERIOD, DEFAULT_RISK_PCT
from app.dashboard import create_dashboard_html, fmt_number, fmt_pct
from app.peers import find_competitors
from app.reporting import print_report
from app.strategy import StockTechnicalValuationStrategy


DASHBOARD_DIR = Path(".cache") / "dashboards"
DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
RUN_CACHE = {}

DEFAULT_TICKERS = ["PFE", "LITE", "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "JPM", "XOM"]


def run_model_with_auto_peers(
    ticker,
    period=DEFAULT_PERIOD,
    capital=DEFAULT_CAPITAL,
    risk_pct=DEFAULT_RISK_PCT,
    peer_count=5,
    output_path=None,
):
    ticker = ticker.upper().strip()
    output_path = output_path or DASHBOARD_DIR / f"{ticker}.html"
    peer_result = find_competitors(ticker, limit=peer_count)
    strategy = StockTechnicalValuationStrategy(
        ticker=ticker,
        peers=peer_result["peers"],
        sector_etf=peer_result["sector_etf"],
        period=period,
        capital=capital,
        risk_pct=risk_pct,
    )
    report, sector_df, comparison_df, price_data, rs_df, backtest = strategy.run()
    print_report(report, sector_df, comparison_df, backtest)

    output = create_dashboard_html(
        report=report,
        sector_df=sector_df,
        comparison_df=comparison_df,
        price_data=price_data,
        rs_df=rs_df,
        backtest=backtest,
        output_path=output_path,
    )

    result = {
        "peer_result": peer_result,
        "report": report,
        "sector_df": sector_df,
        "comparison_df": comparison_df,
        "price_data": price_data,
        "rs_df": rs_df,
        "backtest": backtest,
        "output": output,
    }
    RUN_CACHE[ticker] = result
    return result


def run_webapp(host="127.0.0.1", port=8050, open_browser=False):
    server = ThreadingHTTPServer((host, port), TradingDashboardHandler)
    url = f"http://{host}:{port}"
    print(f"Dashboard interactivo: {url}")
    print("Presiona Ctrl+C para detenerlo.")

    if open_browser:
        webbrowser.open(url)

    server.serve_forever()


class TradingDashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/dashboard":
            self._serve_dashboard(parse_qs(parsed.query).get("ticker", [""])[0].upper())
            return

        if parsed.path == "/result":
            ticker = parse_qs(parsed.query).get("ticker", [""])[0].upper()
            self._send_html(render_portfolio(selected=ticker))
            return

        self._send_html(render_form())

    def do_POST(self):
        if not self.path.startswith("/run"):
            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        form = parse_qs(body)

        tickers = parse_tickers(_field(form, "tickers", "\n".join(DEFAULT_TICKERS)), limit=10)
        period = _field(form, "period", DEFAULT_PERIOD)
        capital = _float_field(form, "capital", DEFAULT_CAPITAL)
        risk_pct = _float_field(form, "risk_pct", DEFAULT_RISK_PCT)
        peer_count = int(_float_field(form, "peer_count", 5))

        results = []
        errors = []

        for ticker in tickers:
            try:
                results.append(
                    run_model_with_auto_peers(
                        ticker=ticker,
                        period=period,
                        capital=capital,
                        risk_pct=risk_pct,
                        peer_count=peer_count,
                    )
                )
            except Exception as exc:
                errors.append(
                    {
                        "ticker": ticker,
                        "error": str(exc),
                        "detail": traceback.format_exc(),
                    }
                )

        if not results:
            self._send_html(render_errors(errors), status=500)
            return

        selected = results[0]["report"]["ticker"]
        self._send_html(render_portfolio(selected=selected, errors=errors))

    def log_message(self, fmt, *args):
        return

    def _serve_dashboard(self, ticker):
        if ticker and ticker in RUN_CACHE:
            path = Path(RUN_CACHE[ticker]["output"])
        else:
            path = next(iter([Path(v["output"]) for v in RUN_CACHE.values()]), None)

        if not path or not path.exists():
            self._send_html(render_form(message="Todavia no hay dashboard generado. Corre el modelo primero."))
            return

        content = path.read_text(encoding="utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(content.encode("utf-8"))

    def _send_html(self, content, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(content.encode("utf-8"))


def parse_tickers(text, limit=10):
    raw = text.replace(",", "\n").replace(";", "\n").splitlines()
    tickers = []
    seen = set()

    for item in raw:
        ticker = item.strip().upper()
        if not ticker or ticker in seen:
            continue
        seen.add(ticker)
        tickers.append(ticker)
        if len(tickers) >= limit:
            break

    return tickers


def _field(form, key, default):
    values = form.get(key)
    if not values:
        return default
    value = values[0].strip()
    return value or default


def _float_field(form, key, default):
    try:
        return float(_field(form, key, str(default)))
    except ValueError:
        return float(default)


def render_form(message=None):
    note = f'<p class="note">{html.escape(message)}</p>' if message else ""
    tickers = html.escape("\n".join(DEFAULT_TICKERS))
    return page_shell(
        "Trading tecnico",
        f"""
        <section class="panel hero">
          <div>
            <h1>Radar de acciones</h1>
            <p>Analiza hasta 10 tickers, encuentra competidores automaticamente y revisa cada dashboard dentro de esta app.</p>
          </div>
        </section>
        {note}
        <section class="panel">
          <form method="post" action="/run">
            <label class="wide">
              <span>Tickers</span>
              <textarea name="tickers" rows="10" autofocus required>{tickers}</textarea>
            </label>
            <label>
              <span>Periodo</span>
              <select name="period">
                <option value="1y">1y</option>
                <option value="2y">2y</option>
                <option value="4y" selected>4y</option>
                <option value="5y">5y</option>
              </select>
            </label>
            <label>
              <span>Capital</span>
              <input name="capital" type="number" step="100" value="{DEFAULT_CAPITAL}">
            </label>
            <label>
              <span>Riesgo %</span>
              <input name="risk_pct" type="number" step="0.1" value="{DEFAULT_RISK_PCT}">
            </label>
            <label>
              <span>Competidores</span>
              <input name="peer_count" type="number" min="1" max="10" value="5">
            </label>
            <button type="submit">Analizar listado</button>
          </form>
        </section>
        """,
    )


def render_portfolio(selected=None, errors=None):
    if not RUN_CACHE:
        return render_form(message="Corre un listado para ver resultados.")

    selected = selected if selected in RUN_CACHE else next(iter(RUN_CACHE))
    selected_result = RUN_CACHE[selected]
    cards = "".join(render_ticker_card(result, selected) for result in RUN_CACHE.values())
    error_html = render_error_list(errors or [])
    report = selected_result["report"]
    peer_result = selected_result["peer_result"]
    peer_items = "".join(f"<li>{html.escape(peer)}</li>" for peer in peer_result["peers"])

    return page_shell(
        f"Radar {selected}",
        f"""
        <section class="panel hero">
          <div>
            <h1>Radar de acciones</h1>
            <p>Selecciona un ticker del listado para ver su dashboard y lectura completa.</p>
          </div>
          <a class="button muted-button" href="/">Nuevo analisis</a>
        </section>
        {error_html}
        <section class="ticker-list">{cards}</section>
        <section class="panel selected-summary">
          <div>
            <span>Ticker</span>
            <strong>{html.escape(report["ticker"])}</strong>
          </div>
          <div>
            <span>Senal</span>
            <strong>{html.escape(report["final_signal"])}</strong>
          </div>
          <div>
            <span>Tecnico</span>
            <strong>{html.escape(report["technical_status"])}</strong>
          </div>
          <div>
            <span>Valuacion</span>
            <strong>{html.escape(report["valuation_status"])}</strong>
          </div>
          <div>
            <span>Fuerza relativa</span>
            <strong>{html.escape(report["relative_strength_status"])}</strong>
          </div>
        </section>
        <section class="panel">
          <h2>Lectura</h2>
          <p>{html.escape(report["explanation"])}</p>
          <h2>Competidores usados</h2>
          <ul class="peers">{peer_items}</ul>
        </section>
        <section class="dashboard-frame">
          <iframe title="Dashboard {html.escape(selected)}" src="/dashboard?ticker={html.escape(selected)}"></iframe>
        </section>
        """,
    )


def render_ticker_card(result, selected):
    report = result["report"]
    ticker = report["ticker"]
    active = " active" if ticker == selected else ""
    return f"""
    <a class="ticker-card{active}" href="/result?ticker={html.escape(ticker)}">
      <span>{html.escape(ticker)}</span>
      <strong>{html.escape(report["final_signal"])}</strong>
      <small>{fmt_number(report["price"])} · {html.escape(report["technical_status"])} · {html.escape(report["valuation_status"])}</small>
    </a>
    """


def render_error_list(errors):
    if not errors:
        return ""

    items = "".join(f"<li><strong>{html.escape(e['ticker'])}</strong>: {html.escape(e['error'])}</li>" for e in errors)
    return f'<section class="panel warning"><h2>Tickers con error</h2><ul>{items}</ul></section>'


def render_errors(errors):
    return page_shell(
        "Error",
        f"""
        <section class="panel">
          <h1>No se pudo correr el listado</h1>
          {render_error_list(errors)}
          <p><a href="/">Volver</a></p>
        </section>
        """,
    )


def page_shell(title, body):
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: #050816;
      color: #e5e7eb;
      font-family: Arial, Helvetica, sans-serif;
      letter-spacing: 0;
    }}
    main {{
      width: min(1280px, calc(100% - 32px));
      margin: 0 auto;
      padding: 32px 0 48px;
    }}
    h1 {{ margin: 0; font-size: clamp(30px, 5vw, 48px); }}
    h2 {{ margin: 0 0 12px; font-size: 20px; }}
    p {{ line-height: 1.55; color: #94a3b8; }}
    a {{ color: #38bdf8; }}
    .panel {{
      background: #0f172a;
      border: 1px solid #263244;
      border-radius: 8px;
      padding: 20px;
      margin-top: 18px;
      box-shadow: 0 16px 42px rgba(0, 0, 0, 0.24);
    }}
    .hero {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 18px;
    }}
    form {{
      display: grid;
      grid-template-columns: 1.6fr repeat(4, minmax(130px, 1fr));
      gap: 14px;
      align-items: end;
    }}
    label span, .selected-summary span {{
      display: block;
      color: #94a3b8;
      font-size: 12px;
      text-transform: uppercase;
      margin-bottom: 7px;
    }}
    input, select, textarea {{
      width: 100%;
      min-height: 42px;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 9px 10px;
      background: #111827;
      color: #e5e7eb;
      font: inherit;
    }}
    textarea {{ resize: vertical; line-height: 1.45; }}
    button, .button {{
      min-height: 42px;
      border: 0;
      border-radius: 6px;
      background: #38bdf8;
      color: #04111f;
      padding: 10px 14px;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
      text-decoration: none;
      text-align: center;
    }}
    .muted-button {{
      background: #1e293b;
      color: #e5e7eb;
      border: 1px solid #334155;
    }}
    .ticker-list {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 12px;
      margin-top: 18px;
    }}
    .ticker-card {{
      display: block;
      min-height: 116px;
      background: #0f172a;
      border: 1px solid #263244;
      border-radius: 8px;
      padding: 14px;
      text-decoration: none;
      color: #e5e7eb;
    }}
    .ticker-card.active {{
      border-color: #38bdf8;
      box-shadow: 0 0 0 1px #38bdf8 inset;
    }}
    .ticker-card span {{
      display: block;
      color: #38bdf8;
      font-weight: 700;
      margin-bottom: 8px;
    }}
    .ticker-card strong {{
      display: block;
      font-size: 15px;
      line-height: 1.25;
      margin-bottom: 8px;
    }}
    .ticker-card small {{
      color: #94a3b8;
      line-height: 1.4;
    }}
    .selected-summary {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px;
    }}
    .selected-summary strong {{
      display: block;
      overflow-wrap: anywhere;
      font-size: 18px;
    }}
    .peers {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      padding: 0;
      margin: 0;
      list-style: none;
    }}
    .peers li {{
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 9px 12px;
      background: #111827;
    }}
    .dashboard-frame {{
      margin-top: 18px;
      border: 1px solid #263244;
      border-radius: 8px;
      overflow: hidden;
      background: #050816;
    }}
    iframe {{
      display: block;
      width: 100%;
      height: 1500px;
      border: 0;
      background: #050816;
    }}
    .note, .warning {{
      background: #1f2937;
      border-color: #f59e0b;
    }}
    @media (max-width: 1100px) {{
      form {{ grid-template-columns: 1fr 1fr; }}
      .ticker-list {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
      .selected-summary {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 640px) {{
      form, .ticker-list, .selected-summary {{ grid-template-columns: 1fr; }}
      .hero {{ align-items: flex-start; flex-direction: column; }}
      iframe {{ height: 1800px; }}
    }}
  </style>
</head>
<body>
  <main>{body}</main>
</body>
</html>"""
