# API

Build the warehouse before starting the API:

```bash
python -m src.pipeline --refresh
uvicorn src.api:app --reload
```

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Warehouse readiness, row counts and observed window. |
| `GET /quality/summary` | Materialized quality controls and station coverage. |
| `GET /stations` | Station-level coverage and timestamp bounds. |
| `GET /trends` | Daily or monthly aggregate for one metric, optionally one station. |
| `GET /gaps` | Station-date records below a requested available-hour threshold. |

All responses are derived from the local snapshot database. Inputs are bounded and the service does not execute arbitrary SQL supplied by a client.
