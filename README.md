# Airbnb Market Intelligence

End-to-end data engineering, analytics, ML, and AI project using the [Inside Airbnb](https://insideairbnb.com/) dataset for **London** (single-city deep dive).

## Suggested review order

1. `README.md` (this file) — setup and run instructions
2. `docs/assumptions_decisions_log.md` — engineering decisions
3. `docs/dataset_overview.md` — dataset familiarization
4. `outputs/final_report.pdf` — written report
5. `src/pipeline/run_city.py` — pipeline entry point
6. `sql/` — star schema analytical queries
7. `dashboard/app.py` — interactive Streamlit application
8. `docs/ai_usage_disclosure.md` — AI tool transparency

## Quick start

```bash
# 1. Create virtual environment
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 2. Configure environment
cp .env.example .env

# 3. Download data and run full pipeline (London)
python -m src.pipeline.run_city --city london

# 4. Run analytics modules
python -m src.analytics.eda
python -m src.analytics.stats
python -m src.ml.price_model
python -m src.ml.clustering
python -m src.ml.forecast
python -m src.nlp.reviews_nlp
python -m src.ai.rag_qa --build-index

# 5. Launch dashboard
streamlit run dashboard/app.py

# 6. Generate PDF reports
python -m src.reporting.generate_final_report
```

## Docker

```bash
docker-compose up --build
```

## Project structure

| Path | Purpose |
|------|---------|
| `config/cities.yaml` | City download URLs and metadata |
| `src/ingestion/` | Data download with retry logic |
| `src/profiling/` | Data quality profiling reports |
| `src/cleaning/` | Standardization and validation |
| `src/enrichment/` | Joins and derived metrics |
| `src/modeling/` | DuckDB star schema loader |
| `src/analytics/` | EDA and statistical analysis |
| `src/ml/` | Price prediction, clustering, forecasting |
| `src/nlp/` | Review sentiment, topics, NER |
| `src/ai/` | Local Ollama RAG and pricing advisor |
| `dashboard/` | Streamlit dashboard |
| `tests/` | pytest unit tests |

## Completed work summary

See `docs/completed_work.md` and the final report.

## City analyzed

- **London** (GBP) — single-city focus for maximum depth

## License

MIT — see project license. Data sourced from [Inside Airbnb](https://insideairbnb.com/) (CC BY 4.0).
