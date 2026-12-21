-- 1. Top 5 fund houses by latest AUM (in crores)
SELECT
    fund_house,
    date AS as_of_date,
    ROUND(aum_crore, 2) AS aum_crore,
    num_schemes
FROM aum_by_fund_house
WHERE date = (SELECT MAX(date) FROM aum_by_fund_house)
ORDER BY aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month across all funds
SELECT
    strftime('%Y-%m', date) AS year_month,
    ROUND(AVG(nav), 4) AS avg_nav,
    COUNT(*) AS nav_records
FROM nav_history
GROUP BY strftime('%Y-%m', date)
ORDER BY year_month;

-- 3. SIP Year-over-Year (YoY) growth (from monthly_sip_inflows)
WITH yearly_sip AS (
    SELECT
        substr(CAST(month AS TEXT), 1, 4) AS year,
        SUM(CAST(sip_inflow_crore AS REAL)) AS total_sip_crore,
        ROUND(AVG(CAST(yoy_growth_pct AS REAL)), 2) AS avg_reported_yoy_pct
    FROM monthly_sip_inflows
    GROUP BY substr(CAST(month AS TEXT), 1, 4)
)
SELECT
    year,
    ROUND(total_sip_crore, 2) AS total_sip_crore,
    ROUND(LAG(total_sip_crore) OVER (ORDER BY year), 2) AS prev_year_sip_crore,
    ROUND(
        (total_sip_crore - LAG(total_sip_crore) OVER (ORDER BY year)) * 100.0 /
        NULLIF(LAG(total_sip_crore) OVER (ORDER BY year), 0),
        2
    ) AS calculated_yoy_growth_pct,
    avg_reported_yoy_pct
FROM yearly_sip
ORDER BY year;

-- 4. Transactions summary by state
SELECT
    COALESCE(state, 'Unknown') AS state,
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount_inr), 2) AS total_amount_inr,
    ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM investor_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- 5. Funds with expense_ratio_pct < 1%
SELECT
    amfi_code,
    fund_house,
    scheme_name,
    category,
    expense_ratio_pct,
    plan
FROM fund_master
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct ASC, scheme_name ASC;

-- 6. Transaction type breakdown (SIP / Lumpsum / Redemption)
SELECT
    transaction_type,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount_inr), 2) AS total_amount_inr,
    ROUND(
        SUM(amount_inr) * 100.0 / (SELECT SUM(amount_inr) FROM investor_transactions),
        2
    ) AS share_pct
FROM investor_transactions
GROUP BY transaction_type
ORDER BY total_amount_inr DESC;

-- 7. Top 5 schemes by 5-year return (excluding anomalies)
SELECT
    amfi_code,
    scheme_name,
    return_5yr_pct,
    expense_ratio_pct,
    max_drawdown_pct
FROM scheme_performance
WHERE COALESCE(is_anomaly, 0) = 0
  AND return_5yr_pct IS NOT NULL
ORDER BY return_5yr_pct DESC
LIMIT 5;

-- 8. Net fund flow by fund house (inflows minus redemptions)
SELECT
    COALESCE(fm.fund_house, 'Unknown') AS fund_house,
    ROUND(SUM(CASE WHEN t.transaction_type IN ('SIP', 'Lumpsum') THEN t.amount_inr ELSE 0 END), 2) AS inflows_inr,
    ROUND(SUM(CASE WHEN t.transaction_type = 'Redemption' THEN t.amount_inr ELSE 0 END), 2) AS outflows_inr,
    ROUND(
        SUM(CASE WHEN t.transaction_type IN ('SIP', 'Lumpsum') THEN t.amount_inr ELSE -t.amount_inr END),
        2
    ) AS net_flow_inr
FROM investor_transactions t
LEFT JOIN fund_master fm ON t.amfi_code = fm.amfi_code
GROUP BY fm.fund_house
ORDER BY net_flow_inr DESC;

-- 9. Average expense ratio and minimum SIP by category
SELECT
    category,
    COUNT(*) AS num_schemes,
    ROUND(AVG(expense_ratio_pct), 2) AS avg_expense_ratio_pct,
    ROUND(AVG(min_sip_amount), 2) AS avg_min_sip_inr
FROM fund_master
GROUP BY category
ORDER BY avg_expense_ratio_pct ASC;

-- 10. Transaction volume by city tier and age group
SELECT
    COALESCE(city_tier, 'Unknown') AS city_tier,
    COALESCE(age_group, 'Unknown') AS age_group,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount_inr), 2) AS total_amount_inr
FROM investor_transactions
GROUP BY city_tier, age_group
ORDER BY total_amount_inr DESC
LIMIT 15;