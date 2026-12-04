import json
import pandas as pd
from utils import DATA_PATH, read_data

ALLOWED_AGG = {"sum", "mean", "min", "max", "count"}

def aggregate(
    metric: str,
    operation: str,
    group_by: str | None = None,
    filter_column: str | None = None,
    filter_value: str | None = None,
    ) -> str:

    """
    Group sales data by a column and calculate an aggregation on a numeric metric, sorted descending.
    Optionally filter records (filter_column == filter_value, case-insensitive) BEFORE grouping.
    PREREQUISITE: Call `get_schema` first to verify exact column names and values.
    Args:
        metric: Existing numeric column to aggregate (e.g., 'revenue', 'quantity', 'price').
        operation: Aggregation function. Must be one of: 'sum', 'mean', 'min', 'max', 'count'.
        group_by: Existing categorical column to group by (e.g., 'product', 'region', 'category') or None for global aggregation.
        filter_column: Optional column name to filter by before grouping (e.g., 'region').
        filter_value: Optional value to match in filter_column (e.g., 'Wroclaw').
    """
    DATA = read_data(DATA_PATH)

    if group_by is not None and group_by != "" and group_by not in DATA.columns:
        return json.dumps({"error": f"Unknown group_by column: {group_by}"})
    if metric not in DATA.columns:
        return json.dumps({"error": f"Unknown metric column: {metric}"})
    if operation not in ALLOWED_AGG:
        return json.dumps({"error": f"Invalid operation. Allowed: {sorted(ALLOWED_AGG)}"})
    if operation != "count" and not pd.api.types.is_numeric_dtype(DATA[metric]):
        return json.dumps({"error": f"Column '{metric}' is not numeric"})

    df = DATA
    
    if filter_column and filter_value is not None:
        if filter_column not in DATA.columns:
            return json.dumps({"error": f"Unknown filter_column: {filter_column}"})
        df = df[df[filter_column].astype(str).str.lower() == str(filter_value).lower()]
        if df.empty:
            return json.dumps({"error": f"No records found for {filter_column} == {filter_value}"})

    if not group_by:
        result = df[metric].agg(operation)
        return json.dumps({
            "metric": metric,
            "operation": operation,
            "filter": {filter_column: filter_value} if filter_column else None,
            "result": round(float(result), 4),
        }, ensure_ascii=False)

    result = df.groupby(group_by, dropna=False)[metric].agg(operation).sort_values(ascending=False).head(30)
    results_dict = {str(k): round(float(v), 4) for k, v in result.items()}

    return json.dumps({
        "group_by": group_by,
        "metric": metric,
        "operation": operation,
        "filter": {filter_column: filter_value} if filter_column else None,
        "results": results_dict,
    }, ensure_ascii=False)
