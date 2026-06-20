-- Analytical demo queries — London star schema
-- Run: duckdb data/processed/airbnb.duckdb < sql/01_top_neighbourhoods.sql

SELECT neighbourhood, city,
       COUNT(*) AS listing_count,
       MEDIAN(price_numeric) AS median_price,
       AVG(review_scores_rating) AS avg_rating
FROM mart_listing_master
WHERE city = 'london'
GROUP BY neighbourhood, city
ORDER BY median_price DESC
LIMIT 15;
