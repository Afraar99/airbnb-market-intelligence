# AI Usage Disclosure

## Tools Used
| Tool | Version / Model | Purpose |
|------|-----------------|---------|
| Cursor | Agent mode | Code scaffolding, pipeline design, documentation |
| Claude | via Cursor | Architecture decisions, code generation, report drafting |

## AI-Assisted Sections
- Project structure and boilerplate (`src/`, `dashboard/`, `docs/`)
- Pipeline modules (ingestion, cleaning, enrichment, DuckDB loader)
- Analytics, ML, NLP module templates
- README and report narrative
- Test cases

## Key Prompts (Summary)
1. "Build Airbnb market intelligence pipeline for Inside Airbnb London data"
2. "Simplify to single city (London) for depth over breadth"
3. "Build production-style pipeline with DuckDB star schema and Streamlit dashboard"

## Output Validation
- All Python modules executed against real downloaded data
- pytest unit tests for cleaning and config
- Statistical outputs verified against pandas/scipy independent calculations
- AI-generated code reviewed and adjusted for column name variations in Inside Airbnb schema

## Modifications Made
- Removed multi-city config after user requested single-city scope
- Added fallback paths when optional deps (XGBoost, Prophet, Ollama) unavailable
- Fixed neighbourhood column name handling (`neighbourhood` vs `neighbourhood_cleansed`)

## Critical Evaluation
- AI accelerated scaffolding; domain validation and pipeline execution were human-verified
- LLM RAG answers require Ollama runtime — documented as optional component
- Report PDF auto-generated; business interpretations validated against EDA outputs
