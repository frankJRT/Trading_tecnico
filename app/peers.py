from app.data import get_fundamental_metrics
import yfinance as yf
from yfinance.screener.query import EQUITY_SCREENER_EQ_MAP


SECTOR_ETF_MAP = {
    "Technology": "XLK",
    "Healthcare": "XLV",
    "Financial Services": "XLF",
    "Consumer Cyclical": "XLY",
    "Consumer Defensive": "XLP",
    "Communication Services": "XLC",
    "Industrials": "XLI",
    "Energy": "XLE",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Basic Materials": "XLB",
}


def infer_sector_etf(sector):
    return SECTOR_ETF_MAP.get(sector, "SPY")


def find_competitors(ticker, limit=5, max_candidates=35):
    ticker = ticker.upper().strip()
    profile = get_fundamental_metrics(ticker)
    sector = profile.get("sector")
    industry = profile.get("industry")
    candidates = []

    candidates.extend(_screen_candidates(ticker, sector, industry, max_candidates))
    candidates.extend(_search_candidates(ticker, profile, max_candidates))

    ranked = _rank_candidates(ticker, profile, candidates)
    peers = [item["ticker"] for item in ranked[:limit]]

    return {
        "ticker": ticker,
        "sector": sector,
        "industry": industry,
        "sector_etf": infer_sector_etf(sector),
        "peers": peers,
        "candidates": ranked,
        "source_note": "Yahoo Finance screener/search via yfinance",
    }


def _screen_candidates(ticker, sector, industry, max_candidates):
    if not sector:
        return []

    screener_sector = _normalize_screener_value("sector", sector)
    screener_industry = _normalize_industry_value(sector, industry)

    filters = [yf.EquityQuery("eq", ["region", "us"])]
    if screener_industry:
        filters.append(yf.EquityQuery("eq", ["industry", screener_industry]))
    elif screener_sector:
        filters.append(yf.EquityQuery("eq", ["sector", screener_sector]))
    else:
        return []

    query = yf.EquityQuery("and", filters)

    try:
        response = yf.screen(query, size=max_candidates, sortField="intradaymarketcap", sortAsc=False)
    except Exception:
        return []

    return _extract_quotes(response, ticker)


def _normalize_industry_value(sector, industry):
    if not industry:
        return None

    valid_by_sector = EQUITY_SCREENER_EQ_MAP.get("industry", {})
    valid_industries = valid_by_sector.get(sector, set())

    return _match_valid_value(industry, valid_industries)


def _normalize_screener_value(field, value):
    if not value:
        return None

    valid_values = EQUITY_SCREENER_EQ_MAP.get(field, set())
    return _match_valid_value(value, valid_values)


def _match_valid_value(value, valid_values):
    value_key = _canonical_screener_text(value)

    for candidate in valid_values:
        if _canonical_screener_text(candidate) == value_key:
            return candidate

    return None


def _canonical_screener_text(value):
    return (
        str(value)
        .lower()
        .replace("&", "and")
        .replace("—", "-")
        .replace("–", "-")
        .replace(" - ", "-")
        .replace("-", "")
        .replace(" ", "")
        .strip()
    )


def _search_candidates(ticker, profile, max_candidates):
    queries = []
    if profile.get("industry"):
        queries.append(profile["industry"])
    if profile.get("sector"):
        queries.append(profile["sector"])

    candidates = []
    for query in queries:
        try:
            result = yf.Search(
                query,
                max_results=max_candidates,
                news_count=0,
                lists_count=0,
                recommended=0,
                raise_errors=False,
            )
        except Exception:
            continue
        candidates.extend(_extract_quotes(result.quotes, ticker))

    return candidates


def _extract_quotes(payload, ticker):
    if isinstance(payload, dict):
        quotes = payload.get("quotes") or payload.get("finance", {}).get("result", [{}])[0].get("quotes", [])
    else:
        quotes = payload or []

    rows = []
    for quote in quotes:
        symbol = quote.get("symbol") or quote.get("ticker")
        if not symbol:
            continue

        symbol = symbol.upper()
        if symbol == ticker or "." in symbol or "-" in symbol:
            continue
        if len(symbol) >= 5 and symbol.endswith("F"):
            continue

        quote_type = quote.get("quoteType") or quote.get("typeDisp") or quote.get("type")
        if quote_type and str(quote_type).upper() not in {"EQUITY", "STOCKS", "STOCK"}:
            continue

        exchange = quote.get("exchange")
        if exchange and exchange.upper() in {"PNK", "OQB", "OQX", "OEM"}:
            continue

        rows.append(
            {
                "ticker": symbol,
                "name": quote.get("shortName") or quote.get("longName") or quote.get("name"),
                "market_cap": quote.get("marketCap") or quote.get("intradaymarketcap"),
                "exchange": exchange,
                "raw": quote,
            }
        )

    return rows


def _rank_candidates(ticker, profile, candidates):
    seen = set()
    ranked = []
    target_sector = profile.get("sector")
    target_industry = profile.get("industry")
    target_market_cap = profile.get("market_cap")

    for item in candidates:
        symbol = item["ticker"]
        if symbol in seen or symbol == ticker:
            continue
        seen.add(symbol)

        try:
            peer_profile = get_fundamental_metrics(symbol)
        except Exception:
            peer_profile = {}

        score = 0
        if peer_profile.get("industry") and peer_profile.get("industry") == target_industry:
            score += 100
        if peer_profile.get("sector") and peer_profile.get("sector") == target_sector:
            score += 30
        if item.get("market_cap"):
            score += 3

        peer_market_cap = peer_profile.get("market_cap") or item.get("market_cap")
        cap_distance = _market_cap_distance(target_market_cap, peer_market_cap)
        if cap_distance is not None:
            score -= cap_distance * 5

        ranked.append(
            {
                "ticker": symbol,
                "name": item.get("name") or peer_profile.get("ticker") or symbol,
                "sector": peer_profile.get("sector"),
                "industry": peer_profile.get("industry"),
                "market_cap": peer_market_cap,
                "score": round(score, 2),
            }
        )

    ranked.sort(key=lambda row: row["score"], reverse=True)
    return ranked


def _market_cap_distance(a, b):
    try:
        a = float(a)
        b = float(b)
    except (TypeError, ValueError):
        return None

    if a <= 0 or b <= 0:
        return None

    small = min(a, b)
    large = max(a, b)
    return large / small
