FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir pandas numpy pyarrow duckdb pyyaml requests rapidfuzz \
    scipy statsmodels scikit-learn matplotlib seaborn plotly streamlit fpdf2 python-dotenv tqdm

COPY . .
ENV DATA_DIR=/app/data
ENV DUCKDB_PATH=/app/data/processed/airbnb.duckdb

CMD ["python", "-m", "src.pipeline.run_city", "--city", "london"]
