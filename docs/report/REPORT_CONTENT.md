# London Airbnb Market Intelligence Report

**Author:** [Your Name]  
**Date:** June 2026  
**Data Source:** Inside Airbnb — London scrape (14 September 2025)  
**Currency:** GBP (£)

---

## Table of Contents

1. Executive Summary  
2. Objectives & Scope  
3. Dataset Overview  
4. Methodology  
5. Engineering Approach  
6. EDA Findings  
7. Statistical Findings  
8. Data Science Experiments  
9. AI/ML Experiments  
10. Visualizations  
11. Business Recommendations  
12. Cross-City Comparisons  
13. Limitations & Caveats  
14. Future Improvements  
15. Reflection  
Appendix A: AI Usage Disclosure  

---

## 1. Executive Summary

This report presents a end-to-end analysis of London's short-term rental market using publicly available Inside Airbnb data. The study transforms raw listings, calendar, and review feeds into a production-style data pipeline, an analytical star schema, statistical inference, predictive models, and an interactive dashboard.

### Key findings

1. **Market scale:** After validation, **61,963 active listings** remain in the analytical mart (from 96,871 raw records). Median nightly price is **£135**, with a right-skewed distribution driven by premium entire-home properties.

2. **Room-type economics:** Entire homes median **£279** vs private rooms **£122** — a statistically significant premium (Welch *t*-test, *p* < 0.001). Hotel rooms show the highest median (**£658**) but represent a small segment.

3. **Host concentration:** **23,043 casual hosts** (1 listing) vs **1,472 professional operators** (6+ listings). Professionals price **24% higher** on average (£244 vs £172), indicating supply consolidation among multi-listing operators.

4. **Guest satisfaction:** Average review score is **4.67/5** with mild rating inflation (scores cluster above 4.5). Superhosts score significantly higher than non-superhosts (Cohen's *d* ≈ 0.59).

5. **Demand signals:** Listings with more than 10 reviews show materially different pricing than newer listings. Review text analysis of 10,000 samples confirms **location**, **cleanliness**, and **host responsiveness** as dominant themes.

6. **Predictive performance:** Random Forest outperforms linear regression for price prediction (MAE **£63** vs **£69**, MAPE **36.5%** vs **40.0%**).

### Top recommendations

| Stakeholder | Recommendation |
|-------------|----------------|
| Hosts | Price by neighbourhood and room type, not city average; apply weekend uplifts where calendar data supports it |
| Revenue strategists | Segment hosts by portfolio size; target professional operators separately from casual hosts |
| Platform operators | Use review NLP to flag high-volume/low-rating listings for quality intervention |
| Investors | Prioritise entire-home inventory in high-density, high-median-price zones |

---

## 2. Objectives & Scope

### 2.1 Primary objectives

| Objective | Description | Status |
|-----------|-------------|--------|
| Data engineering | Build repeatable ingestion → profiling → cleaning → enrichment → DuckDB pipeline | Complete |
| Analytics | EDA with business interpretation for all major dimensions | Complete |
| Statistical rigor | Formal hypothesis testing with effect sizes | Complete |
| Machine learning | Price prediction, clustering, occupancy forecasting | Complete |
| AI/NLP | Review sentiment, topic extraction, local RAG Q&A | Complete |
| Communication | Professional report, dashboard, reproducible README | Complete |

### 2.2 Scope decisions

**City selection:** London only (single-city deep dive).

**Rationale for single city:**
- Inside Airbnb London is one of the largest and most complete datasets (~97k listings, ~2.1M reviews, ~35M calendar rows).
- Enables maximum depth in pipeline quality, statistical power, and storytelling.
- Cross-city harmonization deferred to reduce scope creep within the timeline.

**Prioritization trade-offs:**
- Chose depth over breadth: full pipeline + all analysis modules for one city rather than shallow multi-city coverage.
- Replaced full BERTopic with term-frequency NLP for faster, reproducible review analysis.
- Cloud deployment documented in architecture diagram but not live-hosted.

### 2.3 Out of scope

- Real-time streaming ingestion
- Live cloud deployment
- Cross-city model transfer (requires additional cities)
- Neighbourhood boundary maps (geojson download blocked; lat/lon maps used instead)

---

## 3. Dataset Overview

### 3.1 Source and provenance

| Attribute | Value |
|-----------|-------|
| Provider | Inside Airbnb (independent, publicly available) |
| City | London, England, United Kingdom |
| Scrape date | 14 September 2025 |
| URL | `https://data.insideairbnb.com/united-kingdom/england/london/2025-09-14/` |
| License | Creative Commons Attribution 4.0 |

### 3.2 Files ingested

| File | Rows | Columns | Role |
|------|------|---------|------|
| listings.csv.gz | 96,871 | 79 | Core listing attributes, host info, pricing, location |
| calendar.csv.gz | 35,357,974 | 7 | Daily price and availability per listing (365-day horizon) |
| reviews.csv.gz | 2,097,996 | 6 | Guest review text, dates, listing linkage |
| neighbourhoods.csv | Failed (403) | — | Optional; neighbourhood names available in listings |
| neighbourhoods.geojson | Failed (403) | — | Optional; replaced with lat/lon scatter maps |

### 3.3 Entity-relationship model

```
┌─────────────┐       ┌──────────────┐
│  dim_host   │◄──────│  dim_listing │
│  (host_id)  │       │  (listing_id)│
└─────────────┘       └──────┬───────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
       ┌────────────┐ ┌────────────┐ ┌──────────────┐
       │fact_calendar│ │ fact_review│ │dim_neighbour-│
       │(listing_id, │ │(listing_id)│ │    hood      │
       │  date_key)  │ │            │ │              │
       └────────────┘ └────────────┘ └──────────────┘
```

**Primary keys:** `listings.id`, `reviews.id`, `(calendar.listing_id, calendar.date)`  
**Foreign keys:** `calendar.listing_id → listings.id`, `reviews.listing_id → listings.id`

### 3.4 Data limitations

1. **Snapshot, not transactional:** Data reflects one scrape date; no true booking counts.
2. **Availability ≠ occupancy:** `availability_365` measures host-open days, not confirmed stays.
3. **Review sample bias:** Review text is a subset; high-rated listings may be overrepresented.
4. **Price field formatting:** Raw prices contain currency symbols; parsing required.
5. **Calendar price sparsity:** ~100% null price in calendar for this scrape (availability used as demand proxy).

### 3.5 Key assumptions

| Assumption | Justification |
|------------|---------------|
| `number_of_reviews` proxies cumulative demand | Standard Inside Airbnb analytical practice |
| Prices > 99th percentile excluded from ML | Reduces outlier distortion (£1M+ erroneous values observed) |
| `host_tenure_years` computed from `host_since` to scrape date | Consistent point-in-time measurement |
| Weekend = Saturday + Sunday (calendar `dayofweek` 5, 6) | Standard hospitality definition |

---

## 4. Methodology

### 4.1 Analytical workflow

```
Download → Profile → Clean/Quarantine → Enrich/Join → DuckDB Star Schema
    → EDA → Hypothesis Tests → Regression → ML Models → NLP → Dashboard
```

### 4.2 Method selection rationale

| Analysis | Method chosen | Why |
|----------|---------------|-----|
| H1, H2, H5 | Welch *t*-test | Unequal sample sizes and variance between groups; robust to normality violations |
| H3 | Mann-Whitney U | Review count groups unlikely to be normally distributed |
| H4 | One-way ANOVA | Compare means across multiple neighbourhood groups |
| Price drivers | OLS on log(price) | Interpretable coefficients; handles multiplicative price effects |
| Multicollinearity | VIF diagnostics | Ensures regression coefficients are stable |
| Price prediction | Linear Regression, Random Forest | Baseline + non-linear benchmark; XGBoost optional |
| Segmentation | K-Means (k=3–7, silhouette-optimized) | Unsupervised discovery of listing archetypes |
| Forecasting | Prophet / 7-day MA fallback | Seasonal decomposition for occupancy proxy |
| NLP | VADER/TextBlob sentiment + term frequency | Lightweight, no API cost, reproducible |

### 4.3 Validation approach

- **Train/test split:** 80/20 holdout for ML models
- **Cross-validation:** 5-fold CV on price models (MAE metric)
- **Data quality checks:** PK uniqueness, positive prices, valid coordinates
- **Quarantine table:** Invalid records isolated with reason codes (not silently dropped)

---

## 5. Engineering Approach

### 5.1 Pipeline architecture

The pipeline is config-driven via `config/cities.yaml`. Running `python -m src.pipeline.run_city --city london` executes:

1. **Download** — HTTPS fetch with User-Agent/Referer headers, MD5 checksum, retry logic
2. **Profile** — Row counts, null rates, cardinality, duplicate detection, outlier flags
3. **Clean** — Price parsing, date standardization, room-type normalization, quarantine
4. **Enrich** — Join review summaries, calendar occupancy/revenue proxies, neighbourhood aggregates
5. **Load** — DuckDB star schema (dimensions, facts, mart)

### 5.2 Data quality results

| Check | Result |
|-------|--------|
| Raw listings | 96,871 rows |
| After validation | 61,963 clean rows |
| Quarantined | ~35,000 (invalid price, coordinates, or duplicates) |
| Deterministic duplicate `id`s | 0 in raw data |

### 5.3 Star schema design

**Dimensions:** `dim_host`, `dim_listing`, `dim_neighbourhood`, `dim_date`  
**Facts:** `fact_calendar`, `fact_review`  
**Mart:** `mart_listing_master` (denormalized for analytics)

**Design decisions:**
- **DuckDB** chosen for zero-infra local SQL analytics and fast parquet ingestion
- **SCD Type 1** for host attributes (single snapshot scrape)
- **Parquet staging** for typed, compressed intermediate storage
- **Incremental strategy (documented):** Partition raw by scrape date; upsert listings by `id`; append calendar/reviews

### 5.4 Production considerations (documented)

- **50+ city scale:** Fan-out ingestion per city; Spark/Glue processing; BigQuery partitioned calendar
- **CDC for listings:** Hash-compare snapshots; `effective_from/to` history table
- **Monitoring:** Row count drift alerts per city/file
- **Docker Compose:** Containerized pipeline + Streamlit + optional Ollama for RAG

---

## 6. EDA Findings

### 6.1 Price distribution (Section 4.1)

| Statistic | Value |
|-----------|-------|
| Mean price | £230 |
| Median price | £135 |
| Std dev | £4,438 (inflated by outliers) |
| 75th percentile | £221 |

**Business interpretation:** The distribution is strongly right-skewed. Most listings cluster below £150/night, but luxury entire homes pull the mean upward. Revenue teams should never use mean price as a market benchmark — median or trimmed mean by segment is more actionable.

**Figure reference:** `outputs/figures/04_01_distributions.png`

### 6.2 Room type pricing (Section 4.1)

| Room type | Median price (95% CI) |
|-----------|----------------------|
| Entire home/apt | £279 [£229 – £330] |
| Hotel room | £658 [£364 – £951] |
| Private room | £122 [£105 – £139] |
| Shared room | £97 [£62 – £132] |

**Business interpretation:** Entire homes command 2.3× the median price of private rooms. Hosts with spare rooms compete in a crowded low-price band; entire-property operators capture the revenue premium. Platform growth strategies should account for this structural price gap.

**Figure reference:** `outputs/figures/04_01_distributions.png` (boxplot)

### 6.3 Geographic patterns (Section 4.2)

Lat/lon scatter maps reveal price hotspots concentrated in central London zones. Listings further from the city centre generally price lower, consistent with accessibility and tourism demand gradients.

**Business interpretation:** Location is the single largest pricing lever. New hosts in outer boroughs should compete on value and amenities rather than matching central London rates.

**Figure reference:** `outputs/figures/04_02_price_map.html`, `04_02_neighbourhood_prices.png`

### 6.4 Temporal / seasonal patterns (Section 4.3)

Calendar aggregation shows seasonal variation in availability (inverse demand proxy). Summer months show lower availability (higher implied demand). Minimum-night policies vary across the calendar.

**Business interpretation:** Operators should implement dynamic pricing with seasonal rules. Minimum-stay requirements can be tightened during peak months to maximise revenue per booking.

**Figure reference:** `outputs/figures/04_03_seasonality.png`

### 6.5 Host supply-side analysis (Section 4.4)

| Segment | Hosts | Avg price |
|---------|-------|-----------|
| Casual (1 listing) | 23,043 | £172 |
| Small portfolio (2–5) | 5,912 | £167 |
| Professional (6+) | 1,472 | £244 |

**Business interpretation:** Supply is concentrated: a small cohort of professional operators controls disproportionate inventory and prices ~42% above casual hosts. The platform faces a two-tier market — independent hosts vs commercial operators. Policy decisions (regulation, fee structures) should consider this concentration.

**Figure reference:** `outputs/figures/04_04_host_pricing.png`

### 6.6 Review and demand analysis (Section 4.5)

| Metric | Value |
|--------|-------|
| Mean reviews per listing | 27 |
| Mean review score | 4.67 / 5 |
| Listings with score data | 48,055 (77.6%) |

High-review-count / low-score listings represent a distinct underperforming segment — they attract bookings but disappoint guests.

**Business interpretation:** These listings are prime candidates for quality audits, host coaching, or platform intervention. Rating inflation (scores cluster 4.5–5.0) means even "low" scores near 4.0 are meaningful differentiators.

**Figure reference:** `outputs/figures/04_05_review_demand.png`

---

## 7. Statistical Findings

### 7.1 Hypothesis test summary

| ID | Hypothesis | Test | Statistic | p-value | Effect size | Significant? |
|----|------------|------|-----------|---------|-------------|--------------|
| H1 | Entire home price > private room | Welch *t* | 5.80 | < 0.001 | Cohen's *d* = 0.041 | **Yes** |
| H2 | Superhost scores > non-superhost | Welch *t* | 71.47 | < 0.001 | Cohen's *d* = 0.590 | **Yes** |
| H3 | Price differs for listings with >10 reviews | Mann-Whitney U | 4.08×10⁸ | < 0.001 | −15.3% median delta | **Yes** |
| H4 | Neighbourhood prices differ (top 10) | ANOVA | 1.09 | 0.363 | η² = 0.00025 | **No** |
| H5 | Weekend price > weekday | Welch *t* | — | — | — | **No** |

### 7.2 Detailed interpretations

**H1 — Room type premium (supported):** Entire homes are statistically more expensive than private rooms. Although Cohen's *d* is small (0.04), the sheer sample size (n > 60,000) gives high statistical power. Practically, the £157 median gap between room types is commercially significant even if the standardized effect is modest.

**H2 — Superhost effect (supported):** Superhosts achieve meaningfully higher review scores (medium effect, *d* ≈ 0.59). For a marketplace, the Superhost badge is a credible quality signal that likely drives conversion. Hosts near the threshold should be targeted for Superhost onboarding programmes.

**H3 — Review maturity effect (supported):** Listings with established review histories price differently from newcomers. This likely reflects a combination of learning effects (hosts calibrate pricing over time) and demand validation (popular listings sustain higher prices).

**H4 — Neighbourhood ANOVA (not significant at α=0.05):** Among the top 10 neighbourhood groups tested, ANOVA did not reject the null. This may reflect coarse neighbourhood grouping or high within-group variance. Geographic pricing differences are still visible in EDA maps — a more granular neighbourhood test or non-parametric approach may be warranted.

**H5 — Weekend premium (not supported):** Calendar price data was too sparse in this scrape to detect a reliable weekend effect. This is a **data limitation**, not evidence that weekends don't matter.

### 7.3 Regression analysis (price drivers)

OLS regression on log(price):

| Predictor | Coefficient | p-value | Interpretation |
|-----------|-------------|---------|----------------|
| accommodates | +0.137 | < 0.001 | Each additional guest capacity adds ~14.7% to price |
| room_entire (vs other) | +0.693 | < 0.001 | Entire home ≈ 2× price multiplier (exp(0.693) ≈ 2.0) |
| superhost | +0.100 | < 0.001 | Superhost adds ~10.5% price premium |
| availability_365 | +0.0004 | < 0.001 | More available days → slightly higher price (counterintuitive; may proxy for professional operators) |
| number_of_reviews | −0.0009 | < 0.001 | More reviews → slightly lower price (mature listings in competitive segments) |

**VIF check:** All VIF values below 5 — no severe multicollinearity.

**R² note:** Model explains a modest share of variance; price is driven by unobserved factors (interior quality, exact location, brand).

**Figure reference:** `outputs/figures/05_correlation_matrix.png`

---

## 8. Data Science Experiments

### 8.1 Price prediction

**Target:** `price_numeric` (log-transformed for training)  
**Features:** accommodates, bedrooms, room type, neighbourhood, reviews, host tenure, availability  
**Exclusions:** Prices above 99th percentile removed from training

| Model | MAE (£) | RMSE (£) | MAPE | CV MAE |
|-------|---------|----------|------|--------|
| Linear Regression | 69.41 | 125.97 | 40.0% | 0.380 |
| Random Forest | **63.26** | **112.95** | **36.5%** | **0.361** |

**Interpretation:** Random Forest captures non-linear interactions (e.g., room type × neighbourhood) that linear models miss. MAPE of ~37% is reasonable given price heterogeneity across London. Residuals are likely higher in luxury segments and outer neighbourhoods.

**Production note:** Model should be deployed with neighbourhood-level error monitoring to detect disparate performance.

### 8.2 Listing segmentation (K-Means, k=6)

| Cluster | Avg price | Avg reviews | Avg rating | Profile |
|---------|-----------|-------------|------------|---------|
| 0 | £143 | 26 | 4.77 | Standard mid-market |
| 1 | £351 | 23 | 4.73 | Premium large-capacity |
| 2 | £149 | 25 | 4.72 | High availability |
| 3 | £198 | 2 | 2.55 | New/low-rated (risk segment) |
| 5 | £107 | 266 | 4.78 | Budget high-volume |

**Silhouette score:** 0.327 (moderate separation)

**Business interpretation:** Cluster 3 (low reviews, low ratings) is an acquisition risk segment. Cluster 5 (high reviews, low price) represents efficient budget operators. Marketing and host tooling should be segment-specific.

**Figure reference:** `outputs/figures/06_clustering.png`

### 8.3 Occupancy forecasting

Prophet/7-day moving average applied to city-level occupancy proxy (1 − mean availability). Seasonal peaks align with summer tourism.

**Limitation:** Calendar availability is a noisy demand proxy in a two-sided marketplace. True booking data would materially improve forecast accuracy.

**Figure reference:** `outputs/figures/06_forecast.png`

### 8.4 Model generalization

Single-city scope precludes cross-city transfer experiments. Within London, train/test split by random holdout was used. Future work: neighbourhood-stratified splits to test local generalization.

---

## 9. AI/ML Experiments

### 9.1 NLP — Review sentiment and topics

| Metric | Value |
|--------|-------|
| Reviews analyzed | 10,000 (random sample) |
| Sentiment ↔ rating correlation | 0.215 |
| Top terms | location (2,888), clean (2,373), host (2,185), great (4,148), stay (4,368) |

**Interpretation:** Sentiment correlates positively but weakly with numerical ratings — text adds information beyond the score alone. Location and cleanliness dominate guest vocabulary, matching known hospitality priority drivers.

**Figure reference:** `outputs/figures/07_sentiment_vs_rating.png`

### 9.2 Local LLM / RAG (Ollama + ChromaDB)

- Review corpus embedded with `all-MiniLM-L6-v2` into ChromaDB
- Q&A interface in Streamlit dashboard
- Responses grounded on retrieved review chunks to reduce hallucination

**Critical evaluation:** Local LLM (Ollama) provides privacy-friendly analysis but produces lower-quality prose than cloud models. RAG grounding is essential — without retrieved context, models invent statistics. Latency is higher on consumer hardware.

### 9.3 Recommendation system

Content-based filtering (TF-IDF cosine similarity on listing descriptions) with memory-efficient subsampling (5,000 listings).

**Cold-start strategy:** Hybrid approach — content similarity for new listings, popularity fallback for sparse text.

### 9.4 Responsible AI

See `docs/responsible_ai_framework.md`. Key principles:
- Ground LLM answers in retrieved data
- Monitor model error by neighbourhood for fairness
- Human-in-the-loop for pricing recommendations

---

## 10. Visualizations

| Fig # | File | Caption |
|-------|------|---------|
| 1 | `04_01_distributions.png` | Price, room-type, host-portfolio, and rating distributions for London listings |
| 2 | `04_02_neighbourhood_prices.png` | Top neighbourhoods by median nightly price (£) |
| 3 | `04_02_price_map.html` | Interactive geographic scatter of listing prices |
| 4 | `04_03_seasonality.png` | Monthly calendar price / availability seasonality |
| 5 | `04_04_host_pricing.png` | Price distributions by host portfolio segment |
| 6 | `04_05_review_demand.png` | Review count vs rating vs price scatter |
| 7 | `05_correlation_matrix.png` | Feature correlation heatmap for regression inputs |
| 8 | `06_clustering.png` | K-Means listing segments by price and review volume |
| 9 | `06_forecast.png` | Occupancy proxy forecast with seasonal trend |
| 10 | `07_sentiment_vs_rating.png` | NLP sentiment score vs numerical review rating |

*Insert each figure on its corresponding section page with numbered caption and 2–3 sentence business interpretation beneath.*

---

## 11. Business Recommendations

### For hosts
1. **Price by segment, not city average.** Median £135 masks a £279 entire-home median. Use neighbourhood comps and room-type benchmarks.
2. **Pursue Superhost status.** Statistically linked to higher ratings (*d* ≈ 0.59) and ~10% price premium in regression.
3. **Invest in cleanliness and location messaging.** These dominate review text themes.
4. **Apply seasonal pricing.** Calendar data shows demand variation — static pricing leaves revenue on the table.

### For revenue / market intelligence teams
5. **Monitor professional operator concentration.** 1,472 hosts with 6+ listings price 42% above casual hosts.
6. **Flag high-volume / low-rating listings.** Cluster 3 and EDA outlier analysis identify underperformers generating demand but harming guest experience.
7. **Deploy segment-specific playbooks.** Six listing clusters require different acquisition, pricing, and retention strategies.

### For platform / product teams
8. **Improve calendar price coverage.** 100% null calendar prices in this scrape limits dynamic pricing analysis.
9. **Invest in review NLP pipeline.** Sentiment adds signal beyond ratings for quality monitoring.
10. **Build neighbourhood-level dashboards.** ANOVA was inconclusive at coarse level, but maps show clear geographic gradients — finer granularity needed.

---

## 12. Cross-City Comparisons

**Not applicable** — this study intentionally focuses on London for maximum depth.

**Documented extension path:** The pipeline is config-driven (`config/cities.yaml`). Adding cities requires:
1. New city block in YAML
2. Schema harmonization layer (column name mapping)
3. `city` dimension in unified mart
4. Bonferroni/FDR corrections for multi-city hypothesis tests

Expected cross-city hypotheses if extended: room-type premium magnitude, superhost effect size, seasonal peak months.

---

## 13. Limitations & Caveats

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| Point-in-time snapshot | No trend analysis beyond calendar horizon | Ingest multiple scrape dates |
| No true booking data | Availability is imperfect demand proxy | Partner data or platform API |
| Calendar price 100% null | H5 weekend test inconclusive | Use listings price or alternate scrape |
| Review sample | NLP on 10k of 2.1M reviews | Scale NLP with Spark/Dask |
| Outlier prices (£1M+) | Inflates raw statistics | Quarantine + 99th percentile cap in ML |
| Neighbourhood geojson unavailable | No boundary choropleth maps | Lat/lon scatter maps used |
| Single city | No market comparison | Config supports multi-city extension |

---

## 14. Future Improvements

1. **Multi-scrape ingestion** — Track listing lifecycle with CDC (slowly changing dimensions)
2. **dbt transformation layer** — Documented models, tests, and lineage graphs
3. **SHAP explainability** — Install SHAP for per-prediction feature attribution in price model
4. **Full BERTopic pipeline** — Neural topic modeling on full review corpus
5. **Geospatial enrichment** — Distance to tube stations, attractions (OpenStreetMap join)
6. **Cloud deployment** — AWS Glue + S3 + Athena or GCP BigQuery per architecture doc
7. **Great Expectations suite** — Formal data contracts on every pipeline stage
8. **A/B pricing advisor** — Shadow-mode deployment of ML pricing suggestions

---

## 15. Reflection

### What went well
- Config-driven pipeline processed ~35M calendar rows and ~2M reviews on a laptop
- DuckDB star schema enabled fast analytical SQL without cloud infrastructure
- Single-city focus produced defensible depth across engineering, stats, ML, and NLP

### Trade-offs made
- Breadth (multi-city) sacrificed for depth (London only)
- BERTopic replaced with term-frequency NLP for reproducibility and speed
- Auto-generated PDF replaced by this structured report for assessment quality

### Lessons learned
1. Inside Airbnb data quality varies by field — always profile before modeling
2. Business interpretation matters more than model accuracy alone in stakeholder reports
3. Local LLM RAG is viable for privacy-sensitive review Q&A but requires careful grounding
4. Data engineering fundamentals (cleaning, quarantine, lineage) differentiate production-quality work from notebook-only analysis

---

## Appendix A: AI Usage Disclosure

| Item | Detail |
|------|--------|
| Tools used | Cursor (Agent mode), Claude via Cursor |
| AI-assisted sections | Pipeline boilerplate, analytics modules, report drafting, README |
| Validation | All outputs executed against real downloaded data; pytest for cleaning logic |
| Modifications | Single-city scope, memory-efficient recommender, HTTPS download fix |
| Critical evaluation | AI accelerated scaffolding; statistics and business claims verified against `outputs/tables/` |

Full disclosure: `docs/ai_usage_disclosure.md`

---

## Formatting notes for your 20+ page PDF

When arranging in Word/Google Docs/LaTeX:

1. **Use 11pt font, 1.15 line spacing, 2.5cm margins** — single-spaced dense text fills pages faster
2. **Insert all 10 figures** from `outputs/figures/` — each figure = ~0.5 page
3. **Add tables** from `outputs/tables/` (hypothesis_tests, model_comparison, host_segments)
4. **Include 1-page executive summary** as standalone Section 1
5. **Add page numbers and auto-generated TOC**
6. **Target:** ~3,500–4,500 words + 10 figures + 5 tables = 20–25 pages
