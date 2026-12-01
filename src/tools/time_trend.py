import json
import pandas as pd
from utils import DATA_PATH, read_data

ALLOWED_AGG = {"sum", "mean", "min", "max", "count"}
ALLOWED_PERIODS = {"month": "M", "quarter": "Q", "year": "Y"}

def time_trend(metric: str = "revenue", operation: str = "sum", period: str = "month") -> str:
    """
    Analyze a numeric metric over time (by month, quarter, or year), including change vs previous period,
    biggest drop, and biggest growth.
    Args:
        metric: Existing numeric column to aggregate (default: 'revenue').
        operation: Aggregation function. One of: 'sum', 'mean', 'min', 'max', 'count' (default: 'sum').
        period: Time granularity. One of: 'month', 'quarter', 'year' (default: 'month').
    """
    DATA = read_data(DATA_PATH)

    if metric not in DATA.columns or "date" not in DATA.columns:
        return json.dumps({"error": "Unknown column"})
    if operation != "count" and not pd.api.types.is_numeric_dtype(DATA[metric]):
        return json.dumps({"error": "Invalid metric"})
    if operation not in ALLOWED_AGG:
        return json.dumps({"error": f"Operation not allowed. Use one of {sorted(ALLOWED_AGG)}"})
    if period not in ALLOWED_PERIODS:
        return json.dumps({"error": f"Invalid period. Use one of: {sorted(ALLOWED_PERIODS)}"})

    periods = pd.to_datetime(DATA["date"]).dt.to_period(ALLOWED_PERIODS[period])
    series = DATA.groupby(periods)[metric].agg(operation).sort_index()

    diff = series.diff()
    pct = series.pct_change() * 100

    results = []
    for per, val in series.items():
        results.append({
            "period": str(per),
            "value": round(float(val), 2),
            "diff_prev": None if pd.isna(diff[per]) else round(float(diff[per]), 2),
            "pct_change": None if pd.isna(pct[per]) else round(float(pct[per]), 2),
        })

    valid_diff = diff.dropna()
    biggest_drop = None
    biggest_growth = None
    if not valid_diff.empty:
        drop_per = valid_diff.idxmin()
        growth_per = valid_diff.idxmax()
        biggest_drop = {
            "period": str(drop_per),
            "diff_prev": round(float(diff[drop_per]), 2),
            "pct_change": round(float(pct[drop_per]), 2),
        }
        biggest_growth = {
            "period": str(growth_per),
            "diff_prev": round(float(diff[growth_per]), 2),
            "pct_change": round(float(pct[growth_per]), 2),
        }

    return json.dumps({
        "period": period,
        "metric": metric,
        "operation": operation,
        "biggest_drop": biggest_drop,
        "biggest_growth": biggest_growth,
        "results": results,
    }, ensure_ascii=False)
