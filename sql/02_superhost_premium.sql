-- Superhost premium analysis
SELECT host_is_superhost,
       COUNT(*) AS listings,
       MEDIAN(price_numeric) AS median_price,
       AVG(review_scores_rating) AS avg_rating,
       AVG(occupancy_rate) AS avg_occupancy
FROM mart_listing_master
WHERE city = 'london'
GROUP BY host_is_superhost;
