import json
import pandas as pd
from utils import DATA_PATH, read_data

ALLOWED_AGG = {'sum', 'mean', 'min', 'max', 'count'}
ALLOWED_PERIODS = {'month': 'M', 'quarter': 'Q', 'year': 'Y'}

def time_trend(metric: str, operation: str, period: str) -> str:
    """
    Analyze a numeric metric over time (by month, quarter, or year), including change vs previous period.
    Use this tool for time-based comparisons, trends, growth, or drops over time.
    PREREQUISITE: Call `get_schema` first to verify exact column names and data types.
    Args:
        metric: Existing numeric column to aggregate (e.g., 'revenue', 'quantity', 'price').
        operation: Aggregation function. One of: 'sum', 'mean', 'min', 'max', 'count'.
        period: Time granularity. One of: 'month', 'quarter', 'year'.
    """

    DATA = read_data(DATA_PATH)

    if metric not in DATA.columns or 'date' not in DATA.columns: return json.dumps({"error": "Unknown column"})
    if not pd.api.types.is_numeric_dtype(DATA[metric]): return json.dumps({"error": "Invalid metric"})
    if operation not in ALLOWED_AGG: return json.dumps({"error": f"Operation not allowed. Use one of {ALLOWED_AGG}"})
    if period not in ALLOWED_PERIODS: return json.dumps({"error": f"Invalid period. Use one of: {ALLOWED_PERIODS}"})

    periods = pd.to_datetime(DATA['date']).dt.to_period(ALLOWED_PERIODS[period])
    series = DATA.groupby(periods)[metric].agg(operation).sort_index()

    diff = series.diff()
    pct = series.pct_change() * 100

    results = []

    for per, val in series.items():
        results.append({
            'period': str(per),
            "value": float(val),
            "diff_prev": None if pd.isna(diff[per]) else float(diff[per]),
            "pct_change": None if pd.isna(pct[per]) else float(pct[per]),
        })

    return json.dumps({"period": period, "metric": metric, "operation": operation, "results": results})