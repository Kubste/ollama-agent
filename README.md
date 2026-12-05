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
1. Zainstaluj [uv](https://docs.astral.sh/uv/getting-started/installation/) oraz [Ollama](https://ollama.com/download).
2. Pobierz wybrane modele, np. `ollama pull qwen3:4b` oraz `ollama pull qwen3:8b`.
3. W katalogu głównym projektu uruchom `uv run python prepare.py`.
4. Uruchom serwer FastAPI: `uv run uvicorn app.server:app --reload`.
5. Uruchom klienta: `uv run python -m app.client` lub `python client` (jeśli aktywowano środowisko wirtualne).

## Testy jednostkowe i ewaluacja
- Testy jednostkowe: `pytest -v`
- Benchmark 20 pytań (`qwen3:4b`, `qwen3:8b`, `qwen3:8b+reviewer`): `python evaluate.py`
