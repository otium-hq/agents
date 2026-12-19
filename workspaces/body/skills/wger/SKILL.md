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

## Device ingest

Devices post readings to `POST $WGER_URL/api/v2/measurement/ingest/` (same token auth). One envelope is one timestamp with one or more metrics:

```bash
curl -s -X POST -H "Authorization: Token $WGER_API_TOKEN" -H "Content-Type: application/json" \
  -d '{
    "device_id": "ad-cuff",
    "source": "ble",
    "recorded_at": "2026-12-16T12:00:00Z",
    "metrics": [
      {"key": "blood_pressure_systolic", "value": 122, "unit": "mmHg"},
      {"key": "blood_pressure_diastolic", "value": 78, "unit": "mmHg"},
      {"key": "pulse_rate", "value": 64, "unit": "bpm"}
    ]
  }' "$WGER_URL/api/v2/measurement/ingest/"
```

`recorded_at` must include a timezone. `source` is a free string (max 32), e.g. `ble`, `sensor_sdk`, `health_services`. Each metric takes `key`, `value` (non-negative, max 8 digits / 2 decimal places), `unit`, and optional `context` and `confidence`.

| `device_id` | Keys (accepted unit) |
|---|---|
| `renpho-scale` | `body_weight` (kg) · `body_fat_percent` (%) · `skeletal_muscle_percent` (%) · `visceral_fat` (level) · `bmi` (kg/m^2) · `impedance` (ohm, with `context`) |
| `ad-cuff` | `blood_pressure_systolic` (mmHg) · `blood_pressure_diastolic` (mmHg) · `pulse_rate` (bpm) |
| `galaxy-watch` | `heart_rate` (bpm) · `hrv` (ms) |

Rules:

- Unknown `device_id`, key or unit, a duplicate `key`+`context` pair, a missing field or a naive timestamp rejects the whole envelope with **400** and writes nothing.
- `impedance` also needs `context` = `trunk|arm_left|arm_right|leg_left|leg_right` + `_20khz|_100khz` (e.g. `trunk_20khz`) and a `body_weight` row in the same envelope; it is stored on that weight entry's `extra_data.impedances`.
- A value outside the metric's hard limits is `skipped` per metric with a `reason`, the rest of the envelope is still stored. `hrv` hard limits are 1–500 ms.
- `bmi` is accepted only as a `derived` row (`measurement_id` null); wger calculates BMI itself from weight and profile height.
- Replaying the same envelope is idempotent: rows come back `unchanged` (or `updated` if the value/content changed).
- Stored categories: `pulse_rate` and `heart_rate` both land in **Heart rate** (bpm), `hrv` in **HRV** (ms); systolic and diastolic land in the **Systolic** and **Diastolic** child categories of the **Blood pressure** group (mmHg, created automatically per user).

Response is one object per input metric, in envelope order:

```json
[{"key": "blood_pressure_systolic", "context": "", "status": "created", "measurement_id": "..."}]
```

`status` is one of `created`, `updated`, `unchanged`, `derived`, `skipped` (with `reason`). Read the stored rows back through `GET $WGER_URL/api/v2/measurement/?category=...&date__gte=...`.
