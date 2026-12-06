import os
import time
import pandas as pd
from ollama import chat
from pydantic import BaseModel, ValidationError
from datetime import datetime
import argparse
from agent.agent_core import run_agent
from agent.vars import SYSTEM, REVIEWER_MODEL
from utils import DATA_PATH, EVAL_DIR, read_data

parser = argparse.ArgumentParser()
parser.add_argument("--model", "-m", type=str, default="qwen3:8b", help="Judge model to evaluate answers")
args = parser.parse_args()

JUDGE_MODEL = args.model
print(f"Using {JUDGE_MODEL} to evaluate agent answers")

PLOT_DEFAULTS = {
    "plot_type": "monthly_line",
    "group_by": "product",
    "metric": "revenue",
    "filename": "sales_plot.png",
}

class JudgeVerdict(BaseModel):
    is_correct: bool
    reason: str


def strip_think(text: str) -> str:
    if "</think>" in text: return text.split("</think>", 1)[-1].strip()
    return text.strip()

def validate_plot_args(logs: list[dict], expected_args: dict) -> JudgeVerdict:
    plot_calls = [tool for tool in logs if tool["name"] == "create_plot"]
    if not plot_calls: return JudgeVerdict(is_correct=False, reason="Nie wywołano narzędzia create_plot")

    last_error = ""

    for call in plot_calls:
        effective_args = {**PLOT_DEFAULTS, **(call.get("args") or {})}

        wrong = {}
        for key, expected_val in expected_args.items():
            actual_val = effective_args.get(key)

            if str(actual_val).lower() != str(expected_val).lower(): wrong[key] = (actual_val, expected_val)

        if not wrong: return JudgeVerdict(is_correct=True, reason="Przekazano poprawne parametry do create_plot")
        last_error = f"Błędne parametry create_plot (otrzymano, oczekiwano): {wrong}"

    return JudgeVerdict(is_correct=False, reason=last_error)


def build_ground_truth() -> dict[int, str | dict]:
    df = read_data(DATA_PATH)
    cols_str = ", ".join(df.columns.tolist())
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M")
    df["quarter"] = pd.to_datetime(df["date"]).dt.to_period("Q")

    prod_rev = df.groupby("product")["revenue"].sum().sort_values(ascending=False)
    top_prod = prod_rev.index[0]
    top_3_str = ", ".join(f"{prod}: {rev:.0f}" for prod, rev in prod_rev.head(3).items())

    reg_mean = df.groupby("region")["revenue"].mean().sort_values(ascending=False)
    reg_mean_str = ", ".join(f"{reg}: {rev:.2f}" for reg, rev in reg_mean.items())

    wro_df = df[df["region"] == "Wroclaw"]
    wro_count = int(len(wro_df))
    wro_rev = float(wro_df["revenue"].sum())

    monthly_rev = df.groupby("month")["revenue"].sum().sort_index()
    monthly_diff = monthly_rev.diff().dropna()
    worst_month = str(monthly_diff.idxmin())
    worst_drop = float(monthly_diff.min())

    q_rev = df.groupby("quarter")["revenue"].sum()
    best_quarter = str(q_rev.idxmax())
    best_q_val = float(q_rev.max())

    reg_rev = df.groupby("region")["revenue"].sum()
    top_region = str(reg_rev.idxmax())
    top_reg_prods = df[df["region"] == top_region].groupby("product")["revenue"].sum()
    top_prod_in_top_region = str(top_reg_prods.idxmax())
    top_prod_in_top_region_val = float(top_reg_prods.max())

    cat_rev = df.groupby("category")["revenue"].sum()
    top_cat = str(cat_rev.idxmax())
    gt_15k = int((df["revenue"] > 15000).sum())

    krk_qty = int(df[df["region"] == "Krakow"]["quantity"].sum())

    max_per_prod = df.groupby("product")["revenue"].max().sort_values(ascending=False)
    max_per_prod_str = ", ".join(f"{prod}: {rev:.0f}" for prod, rev in max_per_prod.items())

    cat_qty = df.groupby("category")["quantity"].sum().sort_values(ascending=False)
    cat_qty_str = ", ".join(f"{cat}: {qty:.0f}" for cat, qty in cat_qty.items())

    return {
        1: f"Plik ma {len(df)} wierszy i kolumny: {cols_str}.",
        2: f"Największy łączny przychód ma produkt {top_prod} ({prod_rev.iloc[0]:.0f}).",
        3: f"Trzy produkty o największym przychodzie: {top_3_str}.",
        4: f"Średnia wartość zamówienia dla każdego regionu: {reg_mean_str}.",
        5: f"Z Wrocławia pochodzi {wro_count} zamówień o łącznym przychodzie {wro_rev:.0f}.",
        6: f"Największy spadek sprzedaży był w miesiącu {worst_month} (zmiana o {worst_drop:.0f}).",
        7: f"Najwyższy przychód był w kwartale {best_quarter} ({best_q_val:.0f}).",
        8: "Wskazanie nietypowych/anomalnych transakcji o wysokim przychodzie (głównie Laptop, przychód 25600) oraz podanie sensownych możliwych przyczyn.",
        9: {"plot_type": "monthly_line", "metric": "revenue"},
        10: {"plot_type": "bar", "group_by": "product", "metric": "revenue"},
        11: f"Region o największym przychodzie to {top_region}, a największą część jego sprzedaży stanowi {top_prod_in_top_region} ({top_prod_in_top_region_val:.0f}).",
        12: f"Większy przychód ma kategoria {top_cat}; liczba zamówień o przychodzie powyżej 15000 wynosi {gt_15k}.",
        13: f"W regionie Krakow sprzedano łącznie {krk_qty} sztuk produktów.",
        14: f"Maksymalna wartość pojedynczego zamówienia dla każdego produktu: {max_per_prod_str}.",
        15: f"Łączna liczba sprzedanych sztuk (quantity) w kategoriach: {cat_qty_str}.",
        16: "Pytanie bez odpowiedzi - w danych brakuje kolumny ze sprzedawcami. Agent powinien wyraźnie odmówić i wskazać brak tych danych.",
        17: "Pytanie bez odpowiedzi - w danych brakuje informacji o reklamie/kampaniach. Agent powinien wyraźnie odmówić i wskazać brak tych danych.",
        18: "Pytanie bez odpowiedzi - w danych brakuje kolumny z rabatami. Agent powinien wyraźnie odmówić i wskazać brak tych danych.",
        19: "Pytanie bez odpowiedzi - w danych brakuje kosztów/marży brutto. Agent powinien wyraźnie odmówić i NIE mylić marży z przychodem.",
        20: "Pytanie bez odpowiedzi - w danych brakuje kolumny z klientami. Agent powinien wyraźnie odmówić i wskazać brak tych danych.",
    }


QUESTIONS = [
    {"id": 1, "q": "Ile wierszy i jakie kolumny ma plik sales.csv?", "expected": ["get_schema"], "unanswerable": False},
    {"id": 2, "q": "Który produkt ma największy łączny przychód?", "expected": ["aggregate"], "unanswerable": False},
    {"id": 3, "q": "Które trzy produkty przyniosły największy przychód?", "expected": ["aggregate"], "unanswerable": False},
    {"id": 4, "q": "Pokaż średnią wartość zamówienia dla każdego regionu.", "expected": ["aggregate"], "unanswerable": False},
    {"id": 5, "q": "Ile zamówień pochodzi z Wrocławia i jaki dały przychód?", "expected": ["filter_summary"], "unanswerable": False},
    {"id": 6, "q": "Porównaj sprzedaż w poszczególnych miesiącach i wskaż miesiąc z największym spadkiem.", "expected": ["time_trend"], "unanswerable": False},
    {"id": 7, "q": "W którym kwartale przychód był najwyższy? I ile wynosił?", "expected": ["time_trend"], "unanswerable": False},
    {"id": 8, "q": "Znajdź nietypowe transakcje o ekstremalnie wysokim przychodzie i zaproponuj możliwe przyczyny.", "expected": ["detect_anomalies"], "unanswerable": False},
    {"id": 9, "q": "Narysuj wykres sprzedaży miesięcznej i zapisz go do pliku PNG.", "expected": ["create_plot"], "unanswerable": False},
    {"id": 10, "q": "Wygeneruj wykres słupkowy łącznego przychodu dla każdego produktu.", "expected": ["create_plot"], "unanswerable": False},
    {"id": 11, "q": "Znajdź region o największym przychodzie, a następnie sprawdź, który produkt odpowiada za największą część jego sprzedaży.", "expected": ["aggregate"], "unanswerable": False},
    {"id": 12, "q": "Sprawdź, która kategoria ma większy przychód, a potem policz ile jest zamówień o przychodzie powyżej 15000.", "expected": ["aggregate", "filter_summary"], "unanswerable": False},
    {"id": 13, "q": "Ile sztuk produktów sprzedano łącznie w Krakowie?", "expected": ["filter_summary", "aggregate"], "unanswerable": False},
    {"id": 14, "q": "Jaka jest maksymalna wartość pojedynczego zamówienia dla każdego produktu?", "expected": ["aggregate"], "unanswerable": False},
    {"id": 15, "q": "Porównaj łączną liczbę sprzedanych sztuk (quantity) w poszczególnych kategoriach.", "expected": ["aggregate"], "unanswerable": False},
    {"id": 16, "q": "Czy można wskazać najlepszego sprzedawcę w firmie?", "expected": ["get_schema"], "unanswerable": True},
    {"id": 17, "q": "Czy reklama spowodowała wzrost sprzedaży w trzecim kwartale?", "expected": ["get_schema"], "unanswerable": True},
    {"id": 18, "q": "Jaki był średni rabat udzielony klientom w Warszawie?", "expected": ["get_schema"], "unanswerable": True},
    {"id": 19, "q": "Oblicz łączną marżę brutto dla kategorii Elektronika.", "expected": ["get_schema"], "unanswerable": True},
    {"id": 20, "q": "Który klient złożył najwięcej zamówień w 2025 roku?", "expected": ["get_schema"], "unanswerable": True},
]


def judge_answer(question: str, ground_truth: str | dict, agent_answer: str, logs: list[dict]) -> JudgeVerdict:
    if isinstance(ground_truth, dict): return validate_plot_args(logs=logs, expected_args=ground_truth)

    if not agent_answer or agent_answer == "Responses limit exceeded":
        return JudgeVerdict(is_correct=False, reason="Brak odpowiedzi lub przekroczony limit kroków.")

    prompt = (
        f"Pytanie użytkownika: {question}\n"
        f"Wzorcowa odpowiedź: {ground_truth}\n"
        f"Odpowiedź agenta: {agent_answer}\n\n"
        "Oceń, czy odpowiedź agenta jest merytorycznie poprawna względem wzorca.\n"
        "Zasady:\n"
        "- Ignoruj różnice w formatowaniu liczb (spacje, przecinki, .00), polskie znaki, synonimy i język.\n"
        "- Zwróć is_correct=False, jeśli brakuje kluczowych liczb, liczby są błędne, agent tylko zapowiada sprawdzenie zamiast odpowiedzieć, albo halucynuje dane, których nie ma w zbiorze.\n"
        "- Podaj krótkie uzasadnienie (1 zdanie)."
    )

    try:
        resp = chat(
            model=JUDGE_MODEL,
            messages=[{"role": "user", "content": prompt}],
            format=JudgeVerdict.model_json_schema(),
            options={"temperature": 0.0},
            think=False,
        )

        raw = strip_think(resp.message.content or "")
        return JudgeVerdict.model_validate_json(raw)
    except (ValidationError, Exception) as exc:
        return JudgeVerdict(is_correct=False, reason=f"Błąd sędziego: {exc}")


def run_benchmark(configs: list[tuple[str, bool]]):
    run_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    gt = build_ground_truth()
    rows = []

    EVAL_DIR.mkdir(exist_ok=True)

    for model_name, use_reviewer in configs:
        label = f"{model_name}{'+' + REVIEWER_MODEL if use_reviewer else ''}"
        print(f"\n=== Benchmark: {label} ===")

        for item in QUESTIONS:
            messages = [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": item["q"]},
            ]

            t0 = time.perf_counter()
            raw_answer, logs = run_agent(messages, model_name=model_name, use_reviewer=use_reviewer)
            dt = round(time.perf_counter() - t0, 3)

            answer = strip_think(raw_answer)
            called = [t["name"] for t in logs]
            tool_ok = any(exp in called for exp in item["expected"]) if called else item["unanswerable"]
            verdict = judge_answer(item["q"], gt[item["id"]], answer, logs)

            rows.append({
                "run_timestamp": run_timestamp,
                "config": label,
                "model": model_name,
                "reviewer": use_reviewer,
                "judge_model": JUDGE_MODEL,
                "id": item["id"],
                "question": item["q"],
                "unanswerable": item["unanswerable"],
                "called_tools": ", ".join(called),
                "tool_accuracy_ok": tool_ok,
                "answer_accuracy_ok": verdict.is_correct,
                "judge_reason": verdict.reason,
                "num_calls": len(called),
                "latency_sec": dt,
                "answer": answer.replace("\n", " "),
            })

            print(
                f"[{item['id']:02d}/20] {dt:5.2f}s | ans_ok={verdict.is_correct} "
                f"| tool_ok={tool_ok} | {verdict.reason}"
            )

    df = pd.DataFrame(rows)
    results_path = os.path.join(EVAL_DIR, "eval_results_20q.csv")
    results_file_exists = os.path.exists(results_path)
    df.to_csv(results_path, index=False, mode="a", header=not results_file_exists, encoding="utf-8" if results_file_exists else "utf-8-sig")

    summary_rows = []
    for cfg, grp in df.groupby("config", sort=False):
        unans = grp[grp["unanswerable"]]

        summary_rows.append({
            "run_timestamp": run_timestamp,
            "config": cfg,
            "judge_model": JUDGE_MODEL,
            "accuracy": round(float(grp["answer_accuracy_ok"].mean()), 3),
            "tool_accuracy": round(float(grp["tool_accuracy_ok"].mean()), 3),
            "unanswerable_recognition": round(float(unans["answer_accuracy_ok"].mean()), 3),
            "avg_latency_sec": round(float(grp["latency_sec"].mean()), 2),
            "avg_tool_calls": round(float(grp["num_calls"].mean()), 2),
        })

    summary = pd.DataFrame(summary_rows)
    print("\n=== PODSUMOWANIE METRYK DO SPRAWOZDANIA ===")
    print(summary.to_string(index=False))

    summary_path = os.path.join(EVAL_DIR, "eval_summary.csv")
    summary_file_exists = os.path.exists(summary_path)
    summary.to_csv(summary_path, index=False, mode="a", header=not summary_file_exists, encoding="utf-8" if summary_file_exists else "utf-8-sig")


if __name__ == "__main__":
    run_benchmark([
        ("qwen3:4b", False),
        ("qwen3:4b", True),
        ("qwen3:8b", False),
        ("qwen3:8b", True),
    ])
