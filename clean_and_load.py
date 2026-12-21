import glob
import os
import pandas as pd
from sqlalchemy import create_engine, text

RAW_DIR = "data/raw"
PROCESSED_DIR = "data/processed"
DB_PATH = "bluestock_mf.db"
SCHEMA_FILE = "schema.sql"

os.makedirs(PROCESSED_DIR, exist_ok=True)


def find_raw_file(suffix: str) -> str:
    matches = glob.glob(os.path.join(RAW_DIR, f"*{suffix}"))
    if not matches:
        raise FileNotFoundError(f"No file ending with '{suffix}' found in {RAW_DIR}")
    return matches[0]


def clean_nav_history():
    path = find_raw_file("_nav_history.csv")
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]

    df["date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=True)
    df = df.dropna(subset=["amfi_code", "date"])
    df = df.sort_values(["amfi_code", "date"]).drop_duplicates(
        subset=["amfi_code", "date"], keep="last"
    )
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df["nav"] = df.groupby("amfi_code")["nav"].ffill()
    df = df[df["nav"] > 0].copy()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")

    out_path = os.path.join(PROCESSED_DIR, "nav_history.csv")
    df.to_csv(out_path, index=False)
    print(f"[nav_history] {os.path.basename(path)} -> {len(df)} rows")


def clean_investor_transactions():
    path = find_raw_file("_investor_transactions.csv")
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]

    date_col = "transaction_date" if "transaction_date" in df.columns else "date"
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce", dayfirst=True)
    df = df.dropna(subset=[date_col])
    df[date_col] = df[date_col].dt.strftime("%Y-%m-%d")

    tx_map = {
        "sip": "SIP",
        "systematic investment": "SIP",
        "lumpsum": "Lumpsum",
        "lump sum": "Lumpsum",
        "purchase": "Lumpsum",
        "redemption": "Redemption",
        "redeem": "Redemption",
    }
    if "transaction_type" in df.columns:
        df["transaction_type"] = (
            df["transaction_type"]
            .astype(str)
            .str.strip()
            .str.lower()
            .map(tx_map)
            .fillna("Other")
        )

    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
        df = df[df["amount"] > 0].copy()

    valid_kyc = {"Verified", "Pending", "Rejected", "Registered"}
    if "kyc_status" in df.columns:
        df["kyc_status"] = df["kyc_status"].astype(str).str.strip().str.title()
        df.loc[~df["kyc_status"].isin(valid_kyc), "kyc_status"] = "Unknown"

    df = df.drop_duplicates()
    out_path = os.path.join(PROCESSED_DIR, "investor_transactions.csv")
    df.to_csv(out_path, index=False)
    print(f"[investor_transactions] {os.path.basename(path)} -> {len(df)} rows")


def clean_scheme_performance():
    path = find_raw_file("_scheme_performance.csv")
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]

    return_cols = [c for c in df.columns if "return" in c or "cagr" in c]
    for col in return_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["is_anomaly"] = 0
    for col in return_cols:
        df.loc[(df[col] < -95) | (df[col] > 300), "is_anomaly"] = 1

    if "expense_ratio" in df.columns:
        df["expense_ratio"] = pd.to_numeric(df["expense_ratio"], errors="coerce")
        er_bad = (df["expense_ratio"] < 0.1) | (df["expense_ratio"] > 2.5)
        df.loc[er_bad, "is_anomaly"] = 1

    if "amfi_code" in df.columns:
        df = df.drop_duplicates(subset=["amfi_code"], keep="last")
    else:
        df = df.drop_duplicates()

    out_path = os.path.join(PROCESSED_DIR, "scheme_performance.csv")
    df.to_csv(out_path, index=False)
    print(f"[scheme_performance] {os.path.basename(path)} -> {len(df)} rows")


def clean_remaining_datasets():
    other_suffixes = [
        "_fund_master.csv",
        "_aum_by_fund_house.csv",
        "_monthly_sip_inflows.csv",
        "_category_inflows.csv",
        "_industry_folio_count.csv",
        "_portfolio_holdings.csv",
        "_benchmark_indices.csv",
    ]
    for suffix in other_suffixes:
        path = find_raw_file(suffix)
        df = pd.read_csv(path).drop_duplicates()
        out_name = suffix.lstrip("_")
        out_path = os.path.join(PROCESSED_DIR, out_name)
        df.to_csv(out_path, index=False)
        print(f"[{out_name}] {len(df)} rows")


def load_to_sqlite():
    engine = create_engine(f"sqlite:///{DB_PATH}")
    with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    with engine.begin() as conn:
        for stmt in schema_sql.split(";"):
            if stmt.strip():
                conn.execute(text(stmt.strip()))

    # Load all 10 processed CSVs as tables (plus align core star-schema names where applicable)
    csv_files = sorted(glob.glob(os.path.join(PROCESSED_DIR, "*.csv")))
    for csv_path in csv_files:
        table_name = os.path.splitext(os.path.basename(csv_path))[0]
        df = pd.read_csv(csv_path)
        df.to_sql(table_name, engine, if_exists="replace", index=False)
        with engine.connect() as conn:
            db_count = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).scalar()
        status = "MATCH" if db_count == len(df) else "MISMATCH"
        print(f"[{status}] {table_name}: CSV={len(df)} | DB={db_count}")


if __name__ == "__main__":
    clean_nav_history()
    clean_investor_transactions()
    clean_scheme_performance()
    clean_remaining_datasets()
    load_to_sqlite()