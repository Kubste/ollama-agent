# Lokalny Agent Analityczny CSV (Ollama + FastAPI + Rich)

Aplikacja umożliwiająca analizę danych sprzedażowych (`data/sales.csv`) w języku naturalnym z wykorzystaniem lokalnych modeli językowych (Ollama) oraz deterministycznych narzędzi Pythona (`pandas`, `numpy`, `scipy`, `matplotlib`).

## Architektura i narzędzia (6 tools)
- `get_schema()` — inspekcja struktury pliku CSV, typów kolumn oraz unikalnych wartości kategorii.
- `aggregate()` — agregacje (`sum`, `mean`, `min`, `max`, `count`) z opcjonalnym filtrowaniem wstępnym przed grupowaniem.
- `filter_summary()` — filtrowanie rekordów według warunku (`==`, `!=`, `>`, `<`, `>=`, `<=`).
- `time_trend()` — analiza miesięczna, kwartalna i roczna wraz ze zmianami okres do okresu oraz wskazaniem największego spadku i wzrostu.
- `detect_anomalies()` — detekcja nietypowych transakcji metodami Z-score oraz IQR.
- `create_plot()` — generowanie wykresów PNG do katalogu `plots/`.
- **Tryb Analyst–Reviewer** (`ENABLE_REVIEWER=true`) — drugi agent audytujący zgodność liczb w odpowiedzi z surowymi wynikami narzędzi Pythona.

## Uruchomienie
1. `python -m venv .venv` oraz aktywacja `.venv\Scripts\activate.bat`
2. `pip install ollama pandas numpy matplotlib scipy fastapi uvicorn pydantic pydantic-settings rich pytest httpx`
3. `ollama pull qwen3:4b && ollama pull qwen3:8b`
4. `copy config_template .env`
5. `python -m utils.generate_data`
6. Uruchomienie serwera FastAPI: `uvicorn app.server:app --reload`
7. Uruchomienie klienta terminalowego (w drugim oknie): `python -m app.client`

## Testy jednostkowe i ewaluacja
- Testy jednostkowe: `pytest -v`
- Benchmark 20 pytań (`qwen3:4b`, `qwen3:8b`, `qwen3:8b+reviewer`): `python evaluate.py`
