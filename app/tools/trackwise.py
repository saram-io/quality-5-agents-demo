import pandas as pd
from pathlib import Path

def base_path():
    for p in [Path("/app/sample_data/trackwise"), Path("sample_data/trackwise"), Path("../sample_data/trackwise")]:
        if p.exists():
            return p
    return Path("sample_data/trackwise")

def load_deviations():
    path = base_path() / "deviations.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()

def load_complaints():
    path = base_path() / "complaints.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()

def load_training():
    path = base_path() / "training_matrix.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()

def search_deviations(query: str, top_k=3):
    df = load_deviations()
    if df.empty:
        return []
    q = query.lower()
    df["score"] = df.apply(lambda r: sum(1 for w in q.split() if w in str(r.values).lower()), axis=1)
    return df.sort_values("score", ascending=False).head(top_k).to_dict(orient="records")
