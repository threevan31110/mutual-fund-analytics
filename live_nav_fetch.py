import os
import requests
import pandas as pd

RAW_DATA_DIR = os.path.join("data", "raw")
os.makedirs(RAW_DATA_DIR, exist_ok=True)

BASE_URL = "https://api.mfapi.in/mf/{}"

SCHEMES = {
    "125497": "hdfc_top_100_direct",
    "119551": "sbi_bluechip",
    "120503": "icici_bluechip",
    "118632": "nippon_large_cap",
    "119092": "axis_bluechip",
    "120841": "kotak_bluechip",
}


def fetch_and_save_nav(scheme_code: str, scheme_slug: str) -> None:
    url = BASE_URL.format(scheme_code)
    print(f"Fetching {scheme_slug} ({scheme_code}) from {url}...")

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        payload = response.json()

        meta = payload.get("meta", {})
        data = payload.get("data", [])

        if not data:
            print(f"  [WARN] No NAV data returned for {scheme_code}.")
            return

        df = pd.DataFrame(data)
        df["scheme_code"] = scheme_code
        df["scheme_name"] = meta.get("scheme_name", "")
        df["fund_house"] = meta.get("fund_house", "")
        df["scheme_category"] = meta.get("scheme_category", "")

        df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
        df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
        df = df.sort_values("date", ascending=True).reset_index(drop=True)

        out_path = os.path.join(RAW_DATA_DIR, f"nav_{scheme_code}_{scheme_slug}.csv")
        df.to_csv(out_path, index=False)
        print(f"  [OK] Saved {len(df)} rows to {out_path}")

    except requests.RequestException as e:
        print(f"  [ERROR] Failed to fetch {scheme_code}: {e}")


def main():
    for code, slug in SCHEMES.items():
        fetch_and_save_nav(code, slug)


if __name__ == "__main__":
    main()