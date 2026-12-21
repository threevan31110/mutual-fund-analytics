# Bluestock Mutual Fund Analytics — Data Dictionary

**Database:** `bluestock_mf.db` (SQLite)  
**Schema:** Star Schema (`dim_fund`, `dim_date`, `fact_nav`, `fact_transactions`, `fact_performance`, `fact_aum`)

## dim_fund
Source: `data/processed/dim_fund.csv`
- `amfi_code` (INTEGER, PK): Unique scheme code assigned by AMFI.
- `scheme_name` (TEXT, NOT NULL): Official mutual fund scheme name.
- `amc_name` (TEXT): Asset Management Company name.
- `category` (TEXT): Broad asset class (Equity, Debt, Hybrid).
- `sub_category` (TEXT): SEBI sub-category.
- `plan_type` (TEXT): `Direct` or `Regular`.
- `option_type` (TEXT): `Growth` or `IDCW`.
- `launch_date` (TEXT): Inception date (`YYYY-MM-DD`).
- `risk_level` (TEXT): Riskometer label.
- `benchmark` (TEXT): Benchmark index.

## dim_date
Source: `data/processed/dim_date.csv`
- `date` (TEXT, PK): Calendar date (`YYYY-MM-DD`).
- `year`, `quarter`, `month`, `day` (INTEGER): Calendar parts.
- `month_name`, `day_of_week` (TEXT): Labels.
- `is_weekend` (INTEGER): `1` for weekend, `0` otherwise.

## fact_nav
Source: `data/processed/nav_history.csv`
- `nav_id` (INTEGER, PK): Surrogate ID.
- `amfi_code` (INTEGER, FK -> `dim_fund.amfi_code`): Scheme code.
- `date` (TEXT, FK -> `dim_date.date`): Valuation date.
- `nav` (REAL): Daily NAV (must be > 0; forward-filled on holidays).

## fact_transactions
Source: `data/processed/investor_transactions.csv`
- `transaction_id` (TEXT, PK): Unique transaction ID.
- `investor_id` (TEXT): Anonymized investor ID.
- `amfi_code` (INTEGER, FK -> `dim_fund.amfi_code`): Scheme code.
- `transaction_date` (TEXT, FK -> `dim_date.date`): Transaction date.
- `transaction_type` (TEXT): `SIP`, `Lumpsum`, `Redemption`, or `Other`.
- `amount` (REAL): Amount in INR (> 0).
- `units` (REAL): Units allotted/redeemed.
- `state` (TEXT): Investor state.
- `kyc_status` (TEXT): KYC status enum.

## fact_performance
Source: `data/processed/scheme_performance.csv`
- `amfi_code` (INTEGER, PK, FK -> `dim_fund.amfi_code`): Scheme code.
- `as_of_date` (TEXT, FK -> `dim_date.date`): Snapshot date.
- `return_1m`, `return_3m`, `return_6m`, `return_1y`, `return_3y_cagr`, `return_5y_cagr` (REAL): Return metrics (%).
- `expense_ratio` (REAL): Total expense ratio (expected 0.1%–2.5%).
- `sharpe_ratio`, `alpha`, `beta` (REAL): Risk metrics.
- `is_anomaly` (INTEGER): `1` if returns or expense ratio are outside bounds.

## fact_aum
Source: `data/processed/fact_aum.csv`
- `aum_id` (INTEGER, PK): Surrogate ID.
- `amfi_code` (INTEGER, FK -> `dim_fund.amfi_code`): Scheme code.
- `date` (TEXT, FK -> `dim_date.date`): Snapshot date.
- `aum_crores` (REAL): Assets Under Management in INR Crores (>= 0).