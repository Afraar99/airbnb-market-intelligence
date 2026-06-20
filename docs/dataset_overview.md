# Dataset Overview — London (Inside Airbnb)

Generated: 2026-06-20T10:08:19.517974+00:00

## Business domain context

- **Listing**: A short-term rental property offered on Airbnb.
- **Host**: The account holder managing one or more listings.
- **Review**: Post-stay guest feedback linked to a listing.
- **Calendar**: Daily price and availability snapshot (365-day horizon).

## Source

- Homepage: https://insideairbnb.com/
- Download: http://data.insideairbnb.com/united-kingdom/england/london/2025-09-14/
- Currency: GBP

## Entity relationships

```
listings (id PK) ──< calendar (listing_id FK)
listings (id PK) ──< reviews (listing_id FK)
listings.host_id ──> host attributes (embedded in listings)
listings.neighbourhood ──> neighbourhoods.csv / geojson
```

## File schemas

### calendar.csv.gz
- Rows: 35,357,974 | Columns: 7
- Duplicate rows: 0

| Column | Dtype | Null % | Unique |
|--------|-------|--------|--------|
| listing_id | int64 | 0.0% | 96871 |
| date | str | 0.0% | 369 |
| available | str | 0.0% | 2 |
| price | float64 | 100.0% | 0 |
| adjusted_price | float64 | 100.0% | 0 |
| minimum_nights | int64 | 0.0% | 184 |
| maximum_nights | int64 | 0.0% | 763 |

### listings.csv.gz
- Rows: 96,871 | Columns: 79
- Duplicate rows: 0

| Column | Dtype | Null % | Unique |
|--------|-------|--------|--------|
| id | int64 | 0.0% | 96871 |
| listing_url | str | 0.0% | 96871 |
| scrape_id | int64 | 0.0% | 1 |
| last_scraped | str | 0.0% | 5 |
| source | str | 0.0% | 2 |
| name | str | 0.0% | 93340 |
| description | str | 2.5% | 83379 |
| neighborhood_overview | str | 57.5% | 33388 |
| picture_url | str | 0.0% | 94609 |
| host_id | int64 | 0.0% | 55646 |
| host_url | str | 0.0% | 55646 |
| host_name | str | 0.0% | 16672 |
| host_since | str | 0.0% | 5489 |
| host_location | str | 24.5% | 1766 |
| host_about | str | 48.6% | 24306 |
| host_response_time | str | 32.7% | 4 |
| host_response_rate | str | 32.7% | 92 |
| host_acceptance_rate | str | 28.7% | 101 |
| host_is_superhost | str | 1.8% | 2 |
| host_thumbnail_url | str | 0.0% | 52765 |
| ... | 59 more columns | | |

### reviews.csv.gz
- Rows: 2,097,996 | Columns: 6
- Duplicate rows: 0

| Column | Dtype | Null % | Unique |
|--------|-------|--------|--------|
| listing_id | int64 | 0.0% | 72749 |
| id | int64 | 0.0% | 2097996 |
| date | str | 0.0% | 5324 |
| reviewer_id | int64 | 0.0% | 1768660 |
| reviewer_name | str | 0.0% | 205732 |
| comments | str | 0.0% | 2024256 |

## Limitations

- Snapshot data, not live; no true booking counts.
- Review text is a sample, not exhaustive.
- Scraping artifacts may cause stale or removed listings to appear.
- Price field may include formatting characters requiring parsing.

## Assumptions

- `availability_365` approximates host openness, not realized occupancy.
- `number_of_reviews` proxies cumulative demand.
- Single-city London focus for maximum analytical depth.
