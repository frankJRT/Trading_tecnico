def analyze_technical(data):
    clean = data.dropna(subset=["Close", "EMA_20", "EMA_50", "EMA_200", "EMA_200_SLOPE", "ATR_14"])
    if clean.empty:
        raise ValueError("No hay suficientes datos para calcular indicadores tecnicos.")

    latest = clean.iloc[-1]
    close = latest["Close"]
    ema20 = latest["EMA_20"]
    ema50 = latest["EMA_50"]
    ema200 = latest["EMA_200"]
    ema200_slope = latest["EMA_200_SLOPE"]
    volume_ratio = latest["VOLUME_RATIO"]

    score = 0
    comments = []

    if close > ema200:
        score += 1
        comments.append("Precio arriba de EMA 200")
    else:
        score -= 1
        comments.append("Precio abajo de EMA 200")

    if ema20 > ema50:
        score += 1
        comments.append("Momentum de corto plazo positivo")
    else:
        score -= 1
        comments.append("Momentum de corto plazo negativo")

    if ema50 > ema200 and ema200_slope > 0:
        score += 1
        comments.append("Tendencia primaria alineada")
    elif ema50 < ema200 and ema200_slope < 0:
        score -= 1
        comments.append("Tendencia primaria deteriorada")
    else:
        comments.append("Tendencia primaria mixta")

    if volume_ratio >= 1.15 and close > ema20:
        score += 1
        comments.append("Volumen acompana avance")
    elif volume_ratio >= 1.15 and close < ema20:
        score -= 1
        comments.append("Volumen acompana debilidad")

    recent_data = data.tail(30)
    recent_golden_cross = recent_data["GOLDEN_CROSS"].any()
    recent_death_cross = recent_data["DEATH_CROSS"].any()

    if recent_golden_cross:
        score += 1
        comments.append("Golden cross reciente")
    if recent_death_cross:
        score -= 1
        comments.append("Death cross reciente")

    distance_to_ema200 = ((close / ema200) - 1) * 100

    if score >= 3:
        technical_status = "Alcista"
    elif score <= -3:
        technical_status = "Bajista"
    else:
        technical_status = "Neutral"

    return {
        "close": close,
        "ema20": ema20,
        "ema50": ema50,
        "ema200": ema200,
        "atr14": latest["ATR_14"],
        "volume_ratio": volume_ratio,
        "distance_to_ema200_pct": distance_to_ema200,
        "technical_score": score,
        "technical_status": technical_status,
        "comments": comments,
    }
