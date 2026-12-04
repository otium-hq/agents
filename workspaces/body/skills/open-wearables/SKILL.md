---
name: open-wearables
description: Read the owner's watch, phone and wearable data (sleep, heart rate, HRV, steps, workouts, recovery) from Open Wearables (REST API)
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["OPEN_WEARABLES_URL", "OPEN_WEARABLES_API_KEY"] },
        "primaryEnv": "OPEN_WEARABLES_API_KEY",
      },
  }
---

# Open Wearables

Device data from every connected source (Apple Health, Health Connect, Garmin, Oura...) in one schema. Read-only for you. REST API at `$OPEN_WEARABLES_URL/api/v1/`.

```bash
H="X-Open-Wearables-API-Key: $OPEN_WEARABLES_API_KEY"
curl -s -H "$H" "$OPEN_WEARABLES_URL/api/v1/users"          # find the owner's user id first
curl -s -H "$H" "$OPEN_WEARABLES_URL/api/v1/users/$ID/summaries/sleep?start_date=2026-11-26&end_date=2026-12-03"
```

| Path under `/api/v1/users/{user_id}/` | What it holds |
|---|---|
| `data-sources` | which devices and apps are connected |
| `summaries/activity`, `summaries/sleep`, `summaries/recovery`, `summaries/body` | daily summaries |
| `timeseries` | raw samples: heart rate, HRV, SpO2, weight, steps... |
| `events/workouts`, `events/sleep`, `events/meals` | individual sessions |
| `health-scores` | sleep and resilience scores |

Exact parameters for each: `$OPEN_WEARABLES_URL/openapi.json`.
