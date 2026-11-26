import json
import pandas as pd
from utils import DATA_PATH, read_data

def get_schema() -> str:
    """
    Return the dataset schema: row count, column names, data types, and unique or sample values for text columns. 
    Always call this tool first before filtering or aggregating to check exact column names and valid values.
    """

    DATA = read_data(DATA_PATH)
    columns_info = {}

    for col in DATA.columns:
        info = {"type": str(DATA[col].dtype)}
        if pd.api.types.is_string_dtype(DATA[col]) or DATA[col].dtype == "object":
            unique_vals = DATA[col].dropna().unique().tolist()

            if len(unique_vals) <= 15: info["unique_values"] = unique_vals
            else: info["sample_values"] = unique_vals[:15]

        columns_info[col] = info

    return json.dumps({"rows": len(DATA), "columns": columns_info}, ensure_ascii=False)