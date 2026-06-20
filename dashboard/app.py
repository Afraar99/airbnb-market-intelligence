"""Streamlit dashboard."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure project root is on path when Streamlit runs dashboard/app.py directly
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.ai.pricing_advisor import content_recommendations, pricing_advice
from src.config import FIGURES_DIR, PROCESSED_DIR, TABLES_DIR

CITY = "london"
st.set_page_config(page_title="London Airbnb Intelligence", layout="wide")


@st.cache_data
def load_data():
    master = pd.read_parquet(PROCESSED_DIR / CITY / "mart_listing_master.parquet")
    return master


def main():
    st.title("London Airbnb Market Intelligence")
    st.caption("London Airbnb Market Intelligence — Inside Airbnb Analysis")

    df = load_data()
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Overview", "Geography", "Hosts & Reviews", "ML Insights", "AI Q&A"]
    )

    with tab1:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Listings", f"{len(df):,}")
        c2.metric("Median Price", f"£{df['price_numeric'].median():.0f}")
        c3.metric("Avg Rating", f"{df['review_scores_rating'].mean():.1f}")
        c4.metric("Avg Reviews", f"{df['number_of_reviews'].mean():.0f}")

        fig = px.histogram(df, x="price_numeric", nbins=50, title="Price Distribution (GBP)")
        fig.update_xaxes(range=[0, df["price_numeric"].quantile(0.99)])
        st.plotly_chart(fig, use_container_width=True)

        room = df.groupby("room_type")["price_numeric"].median().reset_index()
        st.plotly_chart(px.bar(room, x="room_type", y="price_numeric", title="Median Price by Room Type"))

    with tab2:
        nb_col = "neighbourhood" if "neighbourhood" in df.columns else "neighbourhood_cleansed"
        map_df = df.dropna(subset=["latitude", "longitude", "price_numeric"]).sample(min(2000, len(df)), random_state=42)
        st.plotly_chart(
            px.scatter_mapbox(
                map_df, lat="latitude", lon="longitude", color="price_numeric",
                size="accommodates", hover_name=nb_col, zoom=10,
                mapbox_style="open-street-map", title="Listing Prices Map",
            ),
            use_container_width=True,
        )
        nb_price = df.groupby(nb_col)["price_numeric"].median().sort_values(ascending=False).head(15).reset_index()
        st.plotly_chart(px.bar(nb_price, x="price_numeric", y=nb_col, orientation="h", title="Top Neighbourhoods"))

    with tab3:
        host_seg = df.groupby("host_id").size().reset_index(name="listings")
        host_seg["segment"] = pd.cut(host_seg["listings"], bins=[0, 1, 5, 1000], labels=["Casual", "Small", "Pro"])
        st.plotly_chart(px.histogram(host_seg, x="listings", nbins=30, title="Listings per Host"))
        st.scatter_chart(df[["number_of_reviews", "review_scores_rating"]].dropna().sample(1000))

    with tab4:
        model_path = TABLES_DIR / "model_comparison.csv"
        if model_path.exists():
            st.dataframe(pd.read_csv(model_path))
        cluster_path = TABLES_DIR / "listing_clusters.csv"
        if cluster_path.exists():
            st.dataframe(pd.read_csv(cluster_path))

        listing_id = st.selectbox("Select listing for recommendations", df["id"].astype(str).head(50))
        if listing_id:
            st.json(content_recommendations(listing_id))
            st.json(pricing_advice(listing_id))

    with tab5:
        st.subheader("Review Insights (RAG)")
        question = st.text_input("Ask about guest reviews", "What do guests say about location?")
        if st.button("Query"):
            try:
                from src.ai.rag_qa import query_rag
                result = query_rag(question)
                st.write(result["answer"])
                with st.expander("Context"):
                    st.text(result.get("context_snippets", ""))
            except Exception as exc:
                st.warning(f"RAG unavailable: {exc}. Ensure Ollama is running and index is built.")

        nlp_path = TABLES_DIR / "nlp_report.json"
        if nlp_path.exists():
            st.json(json.loads(nlp_path.read_text()))


if __name__ == "__main__":
    main()
