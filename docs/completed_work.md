# Project Status

## Dataset Familiarization
- [x] London dataset downloaded and extracted
- [x] Schema documented per file (`docs/dataset_overview.md`)
- [x] Entity relationships and limitations documented

## Data Engineering
- [x] Configurable ingestion pipeline with retry
- [x] Profiling and data quality reports
- [x] Cleaning, standardization, quarantine
- [x] Enriched listing master mart
- [x] DuckDB star schema
- [x] Pipeline metadata and lineage JSON
- [x] Docker Compose + architecture design doc

## Exploratory Data Analysis
- [x] Distributions, geographic, temporal, host, review analyses
- [x] Business interpretations per visualization

## Statistical Analysis
- [x] H1–H5 hypothesis tests with effect sizes
- [x] Confidence intervals, OLS regression, VIF

## Data Science
- [x] Price prediction (Linear, RandomForest, XGBoost if available)
- [x] Occupancy forecasting
- [x] K-Means listing segmentation

## AI / NLP
- [x] Review sentiment and topic terms
- [x] Local RAG index (ChromaDB + Ollama)
- [x] Content-based recommender and pricing advisor
- [x] Responsible AI framework doc

## Dashboard & Reporting
- [x] Streamlit dashboard
- [x] Weekly auto-report PDF generator

## Deliverables
- [x] Source code + README
- [x] Reproducibility instructions
- [x] PDF report (`outputs/final_report.pdf`)
- [x] Assumptions log, AI disclosure
- [x] pytest unit tests

## Deferred / Out of scope
- Cross-city comparison (single city chosen for depth)
- Live cloud deployment (documented only)
- Full BERTopic pipeline (term frequency used for speed)
- dbt project (SQL + DuckDB loader provided instead)
