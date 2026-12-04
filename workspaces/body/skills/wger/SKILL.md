---
name: wger
description: Read and write the owner's workouts, routines, body weight, measurements and nutrition in wger (REST API)
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["WGER_URL", "WGER_API_TOKEN"] },
        "primaryEnv": "WGER_API_TOKEN",
      },
  }
---

# wger

The owner's training and nutrition log. REST API at `$WGER_URL/api/v2/`, JSON in and out.

```bash
curl -s -H "Authorization: Token $WGER_API_TOKEN" "$WGER_URL/api/v2/weightentry/?ordering=-date&limit=5"
curl -s -X POST -H "Authorization: Token $WGER_API_TOKEN" -H "Content-Type: application/json" \
  -d '{"date": "2026-12-03T07:00:00-06:00", "weight": "81.4"}' "$WGER_URL/api/v2/weightentry/"
```

Lists are paginated (`count`, `next`, `results`); use `limit`, `offset` and `ordering`.

| Resource | What it holds |
|---|---|
| `userprofile` | the owner's profile and settings |
| `weightentry` | body weight by date |
| `measurement-category`, `measurement` | other body measurements (waist, body fat, blood pressure...) |
| `routine`, `day`, `slot`, `slot-entry` | training plans |
| `workoutsession`, `workoutlog` | what was actually trained: sessions, sets, reps, weight |
| `exerciseinfo` | exercise catalog, with `?language=2` for English |
| `nutritionplan`, `meal`, `mealitem` | nutrition plans |
| `nutritiondiary` | what was actually eaten |
| `ingredientinfo` | ingredient catalog; search with `?name=` |

Everything else, with fields and filters: `$WGER_URL/api/v2/schema?format=json`.
