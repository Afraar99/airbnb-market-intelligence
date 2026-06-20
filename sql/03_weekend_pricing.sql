-- Weekend vs weekday calendar pricing
SELECT
    CASE WHEN EXTRACT(DOW FROM date_key) IN (0, 6) THEN 'weekend' ELSE 'weekday' END AS day_type,
    AVG(price) AS avg_price,
    COUNT(*) AS observations
FROM fact_calendar
WHERE city = 'london' AND price > 0
GROUP BY day_type;
