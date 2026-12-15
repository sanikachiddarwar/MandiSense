
-- MandiSense: SQL Analysis
-- Database: mandisense_db
-- Table: mandi_prices

-- 1. Monthly Crop Price Trends
SELECT
    crop,
    DATE_TRUNC('month', TO_DATE(arrival_date, 'DD-MM-YYYY')) AS month,
    ROUND(AVG(modal_price), 2) AS avg_modal_price,
    ROUND(MIN(modal_price), 2) AS min_modal_price,
    ROUND(MAX(modal_price), 2) AS max_modal_price,
    COUNT(*) AS total_records
FROM mandi_prices
GROUP BY crop,
    DATE_TRUNC('month', TO_DATE(arrival_date, 'DD-MM-YYYY'))
ORDER BY crop, month;


-- 2. Mandi-wise Price Comparison
SELECT
    crop,
    district,
    market,
    ROUND(AVG(modal_price), 2) AS avg_modal_price,
    ROUND(MIN(modal_price), 2) AS min_price,
    ROUND(MAX(modal_price), 2) AS max_price,
    COUNT(*) AS total_records
FROM mandi_prices
GROUP BY crop, district, market
ORDER BY crop, avg_modal_price DESC;


-- 3. Price Volatility Analysis
SELECT
    crop,
    market,
    district,
    ROUND(AVG(modal_price), 2) AS avg_price,
    ROUND(STDDEV(modal_price), 2) AS price_volatility,
    ROUND(
        (STDDEV(modal_price) / NULLIF(AVG(modal_price), 0)) * 100,
        2
    ) AS volatility_percentage,
    COUNT(*) AS total_records
FROM mandi_prices
GROUP BY crop, market, district
HAVING COUNT(*) >= 10
ORDER BY crop, volatility_percentage DESC;


-- 4. Seasonal Price Analysis
WITH monthly_prices AS (
    SELECT
        crop,
        EXTRACT(MONTH FROM TO_DATE(arrival_date, 'DD-MM-YYYY')) AS month_number,
        ROUND(AVG(modal_price), 2) AS avg_monthly_price
    FROM mandi_prices
    GROUP BY crop,
        EXTRACT(MONTH FROM TO_DATE(arrival_date, 'DD-MM-YYYY'))
),
crop_averages AS (
    SELECT
        crop,
        AVG(avg_monthly_price) AS overall_avg_price
    FROM monthly_prices
    GROUP BY crop
)
SELECT
    m.crop,
    m.month_number,
    TO_CHAR(TO_DATE(m.month_number::TEXT, 'MM'), 'Month') AS month_name,
    m.avg_monthly_price,
    ROUND(
        (m.avg_monthly_price / NULLIF(c.overall_avg_price, 0)) * 100,
        2
    ) AS seasonal_index
FROM monthly_prices m
JOIN crop_averages c ON m.crop = c.crop
ORDER BY m.crop, m.month_number;
