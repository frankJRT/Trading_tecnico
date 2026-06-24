# Trading tecnico

Proyecto en Python para analizar una accion con:

- indicadores tecnicos: EMA 20, EMA 50, EMA 200, ATR y volumen relativo
- valuacion relativa contra competidores
- fuerza relativa contra ETF sectorial
- plan de riesgo
- backtest tecnico
- dashboard HTML
- app web local con boton para buscar competidores y correr el modelo

## Requisitos

- Python 3.10 o superior
- Acceso a internet para descargar datos desde Yahoo Finance por medio de `yfinance`

Dependencias principales:

```powershell
pip install yfinance pandas numpy
```

No se necesita Flask, Streamlit ni Plotly. La app web usa libreria estandar de Python.

## Estructura

```text
trading_tecnico/
  estrategia_01.py       # entrada por consola
  dashboard_app.py       # app web local con boton
  dashboard.html         # dashboard generado por consola
  dashboard_web.html     # dashboard generado por app web
  app/
    config.py            # valores por defecto y pesos de valuacion
    data.py              # descarga de precios/fundamentales y cache yfinance
    indicators.py        # indicadores tecnicos y fuerza relativa
    valuation.py         # peers, multiplos y score de valuacion
    technical.py         # score tecnico
    risk.py              # stop, take profit y tamano de posicion
    backtest.py          # backtest y metricas
    signals.py           # senal final
    strategy.py          # orquestador del modelo
    dashboard.py         # generador HTML
    peers.py             # buscador automatico de competidores
    webapp.py            # servidor web local
    cli.py               # parametros de consola
    reporting.py         # salida en terminal
```

## Uso por consola

Corre el modelo con los valores por defecto:

```powershell
python estrategia_01.py --output dashboard.html
```

Abrir el dashboard generado:

```powershell
start dashboard.html
```

Ejemplo con parametros:

```powershell
python estrategia_01.py --ticker AAPL --peers MSFT,GOOGL,META,NVDA,ORCL --sector-etf XLK --period 2y --capital 50000 --risk-pct 1 --output dashboard.html
```

Parametros disponibles:

```text
--ticker       ticker principal
--peers        competidores separados por coma
--sector-etf   ETF de referencia
--period       periodo de yfinance: 1y, 2y, 4y, 5y
--capital      capital de referencia
--risk-pct     porcentaje de capital arriesgado por operacion
--output       archivo HTML generado
--no-dashboard corre solo en consola sin generar HTML
```

## Uso con boton

Levanta la app web local:

```powershell
python dashboard_app.py --host 127.0.0.1 --port 8050
```

Abre en el navegador:

```text
http://127.0.0.1:8050
```

Flujo:

1. Escribe el ticker.
2. Ajusta periodo, capital, riesgo y numero de competidores.
3. Presiona `Buscar competidores y correr modelo`.
4. La app busca competidores automaticamente.
5. Corre el modelo.
6. Genera `dashboard_web.html`.
7. Presiona `Abrir dashboard`.

Para detener el servidor, usa `Ctrl+C` en la terminal donde lo levantaste.

Si lo dejaste corriendo en segundo plano, puedes buscar el proceso:

```powershell
Get-Process python
```

Y detenerlo:

```powershell
Stop-Process -Id <PID>
```

## Busqueda automatica de competidores

El modulo `app/peers.py` hace lo siguiente:

1. Consulta el perfil del ticker principal en Yahoo Finance.
2. Lee sector e industria.
3. Busca empresas similares con el screener/search de `yfinance`.
4. Filtra instrumentos poco comparables u OTC.
5. Ordena candidatos por coincidencia de industria, sector y tamano.
6. Devuelve los 5 mejores peers.
7. Infere un ETF sectorial, por ejemplo `XLK`, `XLV`, `XLF`, `XLE`.

## Archivos generados

- `.cache/yfinance/`: cache local de Yahoo Finance dentro del proyecto.
- `dashboard.html`: dashboard generado desde consola.
- `dashboard_web.html`: dashboard generado desde la app con boton.
- `__pycache__/`: cache normal de Python.

Estos archivos se pueden regenerar corriendo de nuevo el modelo.

## Verificacion rapida

Compilar todos los modulos:

```powershell
python -m compileall estrategia_01.py dashboard_app.py app
```

Probar el flujo de consola:

```powershell
python estrategia_01.py --ticker LITE --output dashboard.html
```

Probar el buscador automatico sin abrir la app:

```powershell
python -c "from app.peers import find_competitors; print(find_competitors('LITE', limit=5)['peers'])"
```

## Solucion de problemas

Si aparece un error parecido a:

```text
Failed to connect to 127.0.0.1 port 9
```

significa que Python recibio variables de proxy apuntando a un proxy local invalido. El proyecto limpia automaticamente `HTTP_PROXY`, `HTTPS_PROXY` y `ALL_PROXY` cuando apuntan a `http://127.0.0.1:9`. Reinicia la app para que tome el cambio:

```powershell
Get-Process python
Stop-Process -Id <PID>
python dashboard_app.py --host 127.0.0.1 --port 8050
```

## Notas

Este proyecto es una herramienta de analisis y screening, no una recomendacion financiera. Los datos vienen de Yahoo Finance y pueden cambiar, faltar o llegar con retraso. Antes de usar una senal para operar conviene revisar manualmente peers, fundamentales, liquidez, noticias y riesgo.
