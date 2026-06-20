# Responsible AI Framework

## Principles
1. **Grounding**: LLM responses must cite retrieved review context, not invent statistics.
2. **Transparency**: Disclose when answers are AI-generated vs data-driven metrics.
3. **Fairness**: Monitor price model error by neighbourhood; flag disparate impact.
4. **Human-in-loop**: Pricing recommendations are advisory, not auto-applied.

## Model Governance
| Stage | Control |
|-------|---------|
| Training | Exclude outlier prices; document feature exclusions |
| Validation | Segment metrics by room type and neighbourhood |
| Deployment | A/B shadow mode before production pricing changes |
| Monitoring | Weekly drift checks on feature distributions |

## Mitigations
- Re-calibrate models per neighbourhood cluster
- Cap automated price suggestions at ±20% from median comps
- Audit trail for all LLM-generated stakeholder summaries
