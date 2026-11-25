import pandas as pd
from pathlib import Path

def read_data(data_path: Path) -> pd.DataFrame:
    return pd.read_csv(data_path)