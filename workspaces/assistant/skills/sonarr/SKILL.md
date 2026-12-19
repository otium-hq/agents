---
name: sonarr
description: Find, add and track TV series for the owner's library in Sonarr (REST API); downloads go through SABnzbd and land in Jellyfin
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["SONARR_URL", "SONARR_API_KEY"] },
        "primaryEnv": "SONARR_API_KEY",
      },
  }
---

# Sonarr

TV series. Add one and Sonarr grabs its episodes, including new ones as they air, and files them into Jellyfin's TV library. REST API at `$SONARR_URL/api/v3/`, JSON in and out.

```bash
H="X-Api-Key: $SONARR_API_KEY"
curl -s -H "$H" "$SONARR_URL/api/v3/series/lookup?term=severance"      # find it: title, year, tvdbId
curl -s -H "$H" "$SONARR_URL/api/v3/qualityprofile"                     # pick a profile id by name
curl -s -X POST -H "$H" -H "Content-Type: application/json" "$SONARR_URL/api/v3/series" -d '{
  "tvdbId": 371980, "title": "Severance", "qualityProfileId": 4, "rootFolderPath": "/data/media/tv",
  "monitored": true, "seasonFolder": true, "addOptions": { "monitor": "all", "searchForMissingEpisodes": true } }'
```

Confirm the match (title and year) with the owner when the lookup is ambiguous. Default to the `HD-1080p` profile. `addOptions.monitor` takes `all`, `future`, `missing`, `firstSeason`, `latestSeason` or `none`: use what the owner asked for ("just the new season" is `latestSeason`).

| Endpoint | What it does |
|---|---|
| `series` | the library; `series/{id}` for one, with per-season stats |
| `series/lookup?term=` | search for a series to add |
| `episode?seriesId=` | episodes, and which have files |
| `rootfolder`, `qualityprofile` | where series go, and quality choices |
| `queue` | what's downloading now, with progress |
| `calendar?start=&end=` | upcoming episodes |
| `command` | POST `{"name": "SeriesSearch", "seriesId": id}` to search again |

Never delete with `deleteFiles=true` unless the owner says so in this conversation. Everything else: `$SONARR_URL/api/v3/` per the Sonarr API docs.
