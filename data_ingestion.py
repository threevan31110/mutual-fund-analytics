import glob
import os
import pandas as pd

RAW_DATA_DIR = os.path.join("data", "raw")
REPORT_DIR = "reports"
os.makedirs(REPORT_DIR, exist_ok=True)


def load_all_csvs(directory: str) -> dict[str, pd.DataFrame]:
    csv_files = sorted(glob.glob(os.path.join(directory, "*.csv")))
    datasets = {}

    print(f"Found {len(csv_files)} CSV file(s) in {directory}\n")
    for path in csv_files:
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            df = pd.read_csv(path, low_memory=False)
            datasets[name] = df

            print("=" * 70)
            print(f"DATASET: {name}")
            print(f"Shape: {df.shape}")
            print("\nDtypes:")
            print(df.dtypes)
            print("\nHead:")
            print(df.head(5))

            # Anomaly checks
            null_counts = df.isnull().sum()
            null_cols = null_counts[null_counts > 0]
            dup_count = df.duplicated().sum()
            print(f"\nDuplicate rows: {dup_count}")
            if not null_cols.empty:
                print("Columns with nulls:")
                print(null_cols)
            else:
                print("Columns with nulls: None")
            print()

        except Exception as e:
            print(f"[ERROR] Could not load {path}: {e}")

    return datasets


def find_dataset(datasets: dict[str, pd.DataFrame], keyword: str) -> pd.DataFrame | None:
    for name, df in datasets.items():
        if keyword.lower() in name.lower():
            return df
    return None


def find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    lower_map = {col.lower(): col for col in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def explore_fund_master(fund_master: pd.DataFrame) -> None:
    print("=" * 70)
    print("EXPLORING FUND MASTER")
    print("=" * 70)

    col_groups = {
        "Fund Houses": ["fund_house", "amc", "amc_name"],
        "Categories": ["category", "scheme_category"],
        "Sub-categories": ["sub_category", "scheme_sub_category"],
        "Risk Grades": ["risk_category", "risk_grade", "risk_level", "riskometer"],
    }

    for label, candidates in col_groups.items():
        col = find_column(fund_master, candidates)
        if col:
            uniques = sorted(fund_master[col].dropna().astype(str).unique().tolist())
            print(f"\nUnique {label} ({len(uniques)}):")
            for val in uniques:
                print(f"  - {val}")
        else:
            print(f"\n{label}: Column not found (checked {candidates})")


def validate_amfi_codes(fund_master: pd.DataFrame, nav_history: pd.DataFrame) -> str:
    code_candidates = ["amfi_code", "scheme_code", "amfi_scheme_code"]
    fm_col = find_column(fund_master, code_candidates)
    nav_col = find_column(nav_history, code_candidates)

    if not fm_col or not nav_col:
        return (
            "Data Quality Summary: Could not automatically locate AMFI scheme code "
            f"column. fund_master cols={list(fund_master.columns)}, "
            f"nav_history cols={list(nav_history.columns)}"
        )

    fm_codes = set(fund_master[fm_col].dropna().astype(str).str.strip())
    nav_codes = set(nav_history[nav_col].dropna().astype(str).str.strip())

    missing_in_nav = sorted(fm_codes - nav_codes)
    extra_in_nav = sorted(nav_codes - fm_codes)

    summary_lines = [
        "# Day 1 Data Quality Summary",
        f"- Total unique AMFI codes in `fund_master`: {len(fm_codes)}",
        f"- Total unique AMFI codes in `nav_history`: {len(nav_codes)}",
        f"- Codes in `fund_master` missing from `nav_history`: {len(missing_in_nav)}",
        f"- Extra codes in `nav_history` not in `fund_master`: {len(extra_in_nav)}",
    ]

    if missing_in_nav:
        summary_lines.append(
            f"- Sample missing codes: {', '.join(missing_in_nav[:10])}"
        )
    else:
        summary_lines.append("- Validation status: PASS (100% coverage in nav_history).")

    summary = "\n".join(summary_lines)
    print("\n" + "=" * 70)
    print(summary)
    print("=" * 70)

    report_path = os.path.join(REPORT_DIR, "day1_data_quality_summary.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(summary + "\n")
    print(f"\nSaved summary to {report_path}")
    return summary


def main():
    datasets = load_all_csvs(RAW_DATA_DIR)

    fund_master = find_dataset(datasets, "fund_master")
    nav_history = find_dataset(datasets, "nav_history")

    if fund_master is not None:
        explore_fund_master(fund_master)
    else:
        print("[WARN] fund_master CSV not found in data/raw/.")

    if fund_master is not None and nav_history is not None:
        validate_amfi_codes(fund_master, nav_history)
    else:
        print("[WARN] Skipping AMFI validation: ensure both fund_master and nav_history CSVs are in data/raw/.")


if __name__ == "__main__":
    main()
