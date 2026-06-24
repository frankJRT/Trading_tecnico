def final_signal(technical, valuation_status, rs_analysis):
    tech = technical["technical_status"]
    rs_status = rs_analysis["status"]
    rs_score = rs_analysis["score"]

    if tech == "Alcista" and valuation_status in ["Barata", "Razonable"] and rs_score >= 0:
        signal = "COMPRA / ACUMULACION"
        explanation = "La accion tiene tendencia positiva, valuacion aceptable y fuerza relativa no desfavorable."
    elif tech == "Alcista" and valuation_status in ["Barata", "Razonable"] and rs_score < 0:
        signal = "VIGILAR / ESPERAR FUERZA RELATIVA"
        explanation = "La tendencia luce positiva, pero la accion aun esta debil frente al benchmark."
    elif tech == "Alcista" and valuation_status == "Cara":
        signal = "ESPERAR PULLBACK"
        explanation = "La tendencia es positiva, pero la valuacion luce elevada frente al sector."
    elif tech == "Neutral" and valuation_status == "Barata" and rs_score >= 0:
        signal = "VIGILAR"
        explanation = "La accion parece barata, pero todavia necesita confirmar tendencia."
    elif tech == "Bajista" and valuation_status == "Barata":
        signal = "BARATA PERO DEBIL"
        explanation = "Puede tener valor relativo, pero tecnicamente sigue debil."
    elif tech == "Bajista" and valuation_status == "Cara":
        signal = "EVITAR"
        explanation = "La accion esta tecnicamente debil y ademas luce cara frente al sector."
    else:
        signal = "ESPERAR"
        explanation = "No hay suficiente confirmacion tecnica, relativa y de valuacion."

    if rs_status != "Sin benchmark":
        explanation += f" Fuerza relativa: {rs_status}."

    return signal, explanation
