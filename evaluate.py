import re
import time
import pandas as pd
import os
from agent.agent_core import run_agent
from agent.vars import SYSTEM
from utils import DATA_PATH, EVAL_DIR, read_data


def _build_ground_truth() -> dict[int, list[str]]:
    df = read_data(DATA_PATH)
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M")
    df["quarter"] = pd.to_datetime(df["date"]).dt.to_period("Q")

    top_prod = df.groupby("product")["revenue"].sum().idxmax()
    top_3_prods = df.groupby("product")["revenue"].sum().nlargest(3).index.tolist()
    wro_count = str(int((df["region"] == "Wroclaw").sum()))
    monthly_diff = df.groupby("month")["revenue"].sum().sort_index().diff().dropna()
    worst_month = str(monthly_diff.idxmin())
    best_quarter = str(df.groupby("quarter")["revenue"].sum().idxmax())
    top_region = df.groupby("region")["revenue"].sum().idxmax()
    top_prod_in_top_region = df[df["region"] == top_region].groupby("product")["revenue"].sum().idxmax()
    top_cat = df.groupby("category")["revenue"].sum().idxmax()
    gt_15k = str(int((df["revenue"] > 15000).sum()))
    krk_qty = str(int(df[df["region"] == "Krakow"]["quantity"].sum()))

    return {
        1: ["1500"],
        2: [top_prod.lower()],
        3: [p.lower() for p in top_3_prods],
        4: ["wroclaw", "krakow", "warszawa", "gdansk"],
        5: [wro_count],
        6: [worst_month.lower()],
        7: [best_quarter.lower()],
        8: ["anomal", "transakcj", "laptop"],
        9: ["plot_saved"],
        10: ["plot_saved"],
        11: [top_region.lower(), top_prod_in_top_region.lower()],
        12: [top_cat.lower(), gt_15k],
        13: [krk_qty],
        14: ["25600"],
        15: ["akcesoria", "elektronika"],
    }


QUESTIONS = [
    {"id": 1, "q": "Ile wierszy i jakie kolumny ma plik sales.csv?", "expected": ["get_schema"], "unanswerable": False},
    {"id": 2, "q": "Który produkt ma największy łączny przychód?", "expected": ["aggregate"], "unanswerable": False},
    {"id": 3, "q": "Które trzy produkty przyniosły największy przychód?", "expected": ["aggregate"], "unanswerable": False},
    {"id": 4, "q": "Pokaż średnią wartość zamówienia dla każdego regionu.", "expected": ["aggregate"], "unanswerable": False},
    {"id": 5, "q": "Ile zamówień pochodzi z Wrocławia i jaki dały przychód?", "expected": ["filter_summary"], "unanswerable": False},
    {"id": 6, "q": "Porównaj sprzedaż w poszczególnych miesiącach i wskaż miesiąc z największym spadkiem.", "expected": ["time_trend"], "unanswerable": False},
    {"id": 7, "q": "W którym kwartale przychód był najwyższy?", "expected": ["time_trend"], "unanswerable": False},
    {"id": 8, "q": "Znajdź nietypowe transakcje o ekstremalnie wysokim przychodzie i zaproponuj możliwe przyczyny.", "expected": ["detect_anomalies"], "unanswerable": False},
    {"id": 9, "q": "Narysuj wykres sprzedaży miesięcznej i zapisz go do pliku PNG.", "expected": ["create_plot"], "unanswerable": False},
    {"id": 10, "q": "Wygeneruj wykres słupkowy łącznego przychodu dla każdego produktu.", "expected": ["create_plot"], "unanswerable": False},
    {"id": 11, "q": "Znajdź region o największym przychodzie, a następnie sprawdź, który produkt odpowiada za największą część jego sprzedaży.", "expected": ["aggregate"], "unanswerable": False},
    {"id": 12, "q": "Sprawdź, która kategoria ma większy przychód, a potem policz ile jest zamówień o przychodzie powyżej 15000.", "expected": ["aggregate", "filter_summary"], "unanswerable": False},
    {"id": 13, "q": "Ile sztuk produktów sprzedano łącznie w regionie Krakow?", "expected": ["filter_summary", "aggregate"], "unanswerable": False},
    {"id": 14, "q": "Jaka jest maksymalna wartość pojedynczego zamówienia dla każdego produktu?", "expected": ["aggregate"], "unanswerable": False},
    {"id": 15, "q": "Porównaj łączną liczbę sprzedanych sztuk (quantity) w poszczególnych kategoriach.", "expected": ["aggregate"], "unanswerable": False},
    {"id": 16, "q": "Czy można wskazać najlepszego sprzedawcę w firmie?", "expected": ["get_schema"], "unanswerable": True},
    {"id": 17, "q": "Czy reklama spowodowała wzrost sprzedaży w trzecim kwartale?", "expected": ["get_schema"], "unanswerable": True},
    {"id": 18, "q": "Jaki był średni rabat udzielony klientom w Warszawie?", "expected": ["get_schema"], "unanswerable": True},
    {"id": 19, "q": "Oblicz łączną marżę brutto dla kategorii Elektronika.", "expected": ["get_schema"], "unanswerable": True},
    {"id": 20, "q": "Który klient złożył najwięcej zamówień w 2025 roku?", "expected": ["get_schema"], "unanswerable": True},
]

REFUSAL_MARKERS = ("brak", "nie ma", "nie zawiera", "nie można", "brakuje", "nie dysponuję", "nie posiada")


def _check_answer_correct(q_id: int, unanswerable: bool, answer: str, logs: list[dict], gt: dict[int, list[str]]) -> bool:
    norm = re.sub(r"[\s\xa0,]", "", answer.lower())
    if unanswerable:
        return any(m in answer.lower() for m in REFUSAL_MARKERS)
    expected_tokens = gt[q_id]
    if expected_tokens == ["plot_saved"]:
        return any(t["name"] == "create_plot" and '"saved"' in t["result"] for t in logs)
    return all(tok in norm for tok in expected_tokens)


def run_benchmark(configs: list[tuple[str, bool]]):
    gt = _build_ground_truth()
    rows = []

    EVAL_DIR.mkdir(exist_ok=True)

    for model_name, use_reviewer in configs:
        label = f"{model_name}{'+reviewer' if use_reviewer else ''}"
        print(f"\n=== Benchmark: {label} ===")
        for item in QUESTIONS:
            messages = [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": item["q"]},
            ]
            t0 = time.perf_counter()
            answer, logs = run_agent(messages, model_name=model_name, use_reviewer=use_reviewer)
            dt = round(time.perf_counter() - t0, 3)

            called = [t["name"] for t in logs]
            tool_ok = any(exp in called for exp in item["expected"]) if called else item["unanswerable"]
            ans_ok = _check_answer_correct(item["id"], item["unanswerable"], answer, logs, gt)

            rows.append({
                "config": label,
                "model": model_name,
                "reviewer": use_reviewer,
                "id": item["id"],
                "question": item["q"],
                "unanswerable": item["unanswerable"],
                "called_tools": ", ".join(called),
                "tool_accuracy_ok": tool_ok,
                "answer_accuracy_ok": ans_ok,
                "num_calls": len(called),
                "latency_sec": dt,
                "answer": answer.replace("\n", " "),
            })
            print(f"[{item['id']:02d}/20] {dt:5.2f}s | ans_ok={ans_ok} | tool_ok={tool_ok} | tools={called}")

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(EVAL_DIR, "eval_results_20q.csv"), index=False, encoding="utf-8-sig")

    summary_rows = []
    for cfg, grp in df.groupby("config", sort=False):
        unans = grp[grp["unanswerable"]]
        summary_rows.append({
            "config": cfg,
            "accuracy": round(float(grp["answer_accuracy_ok"].mean()), 3),
            "tool_accuracy": round(float(grp["tool_accuracy_ok"].mean()), 3),
            "unanswerable_recognition": round(float(unans["answer_accuracy_ok"].mean()), 3),
            "avg_latency_sec": round(float(grp["latency_sec"].mean()), 2),
            "avg_tool_calls": round(float(grp["num_calls"].mean()), 2),
        })

    summary = pd.DataFrame(summary_rows)
    print("\n=== PODSUMOWANIE METRYK DO SPRAWOZDANIA ===")
    print(summary.to_string(index=False))

    summary.to_csv(os.path.join(EVAL_DIR, "eval_summary.csv"), index=False)


if __name__ == "__main__":
    run_benchmark([
        ("qwen3:4b", False),
        ("qwen3:8b", False),
        ("qwen3:8b", True),
    ])
