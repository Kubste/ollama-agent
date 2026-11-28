import json
import pandas as pd
from utils import DATA_PATH, read_data

ALLOWED_AGG = {'sum', 'mean', 'min', 'max', 'count'}

def aggregate(metric: str, operation: str, group_by: str | None = None) -> str:
    """
    Group sales data by a column and calculate an aggregation on a numeric metric, sorted descending.
    PREREQUISITE: Call `get_schema` first to verify exact column names and data types.
    Args:
        group_by: Existing categorical or text column to group by (e.g., 'product', 'region', 'category') Use None value for global aggregation.
        metric: Existing numeric column to aggregate (e.g., 'revenue', 'quantity', 'price').
        operation: Aggregation function to apply. Must be one of: 'sum', 'mean', 'min', 'max', 'count'.
    """

    DATA = read_data(DATA_PATH)

    if group_by is not None and group_by not in DATA.columns:
        return json.dumps({'error':'Unknown column'})

    if metric not in DATA.columns:
        return json.dumps({"error": "Unknown column"})
    
    if not pd.api.types.is_numeric_dtype(DATA[metric]) or operation not in ALLOWED_AGG:
        return json.dumps({'error':'Invalid metric or operation'})

    if not group_by:
        result = DATA[metric].agg(operation)
        return json.dumps({'metric': metric, 'operation': operation, 'result': float(result)})
    
    result = DATA.groupby(group_by, dropna=False)[metric].agg(operation).sort_values(ascending=False)

    return json.dumps({'group_by': group_by, 'metric': metric, 'operation': operation, 'results':result.to_dict()}, ensure_ascii=False)
