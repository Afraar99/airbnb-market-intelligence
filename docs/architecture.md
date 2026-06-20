# Cloud-Scale Architecture (Design)

## Current (Local)
```
Inside Airbnb HTTP → Python ingestion → Parquet staging → DuckDB star schema → Analytics/ML
```

## Target (50+ Cities)
```mermaid
flowchart LR
    scheduler[Airflow_Prefect] --> ingest[Parallel_City_Ingest]
    ingest --> s3[S3_Raw_Zone]
    s3 --> spark[Spark_Glue_Processing]
    spark --> bq[BigQuery_Partitioned]
    bq --> dbt[dbt_Marts]
    dbt --> bi[Looker_Streamlit]
    spark --> ge[Great_Expectations]
```

## Calendar Partitioning
- Partition by `(city, year_month)` — calendar is largest file per city
- Predicate pushdown on date range queries

## CDC for Listings
- Hash snapshot columns per `listing_id`
- `listings_history` table with `effective_from`, `effective_to`, `is_current`

## Production Readiness
- **Monitoring**: Row count drift alerts per city/file
- **SLA**: 24h freshness post Inside Airbnb scrape
- **Cost**: Spot instances for Spark; lifecycle policies on S3 raw (>90 days → Glacier)
