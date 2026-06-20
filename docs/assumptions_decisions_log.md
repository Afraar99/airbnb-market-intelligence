# Assumptions & Decisions Log

## Scope
- **Decision**: Single-city focus on London for maximum depth.
- **Alternatives**: 2–3 city comparison (NYC, Barcelona).
- **Trade-off**: No cross-city harmonization; deeper London-specific insights.

## Data
- **Assumption**: `availability_365` proxies host openness, not realized occupancy.
- **Assumption**: `number_of_reviews` proxies cumulative demand.
- **Assumption**: Price strings stripped of currency symbols map to GBP numeric values.

## Engineering
- **Tool**: DuckDB for local star schema — zero infra, fast SQL, reproducible.
- **Tool**: Lightweight Python orchestration over Prefect — simpler setup for take-home.
- **Tool**: Parquet staging format — columnar, typed, fast reads.
- **Incremental**: Raw partitioned by scrape date; listings upserted by `id`; calendar/reviews appended.

## Analytics
- **Outliers**: Prices above 99th percentile excluded from ML training.
- **H5**: Weekend = Saturday/Sunday from calendar `date`.

## AI
- **LLM**: Local Ollama only (no paid API). RAG grounded on retrieved review chunks.
- **Fallback**: Template answers when Ollama unavailable.

## Modeling
- **Target**: log1p(price) for regression stability.
- **Star schema**: SCD Type 1 for host attributes (snapshot scrape).
