---
name: radarr
description: Find, add and track movies for the owner's library in Radarr (REST API); downloads go through SABnzbd and land in Jellyfin
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["RADARR_URL", "RADARR_API_KEY"] },
        "primaryEnv": "RADARR_API_KEY",
      },
  }
---

# Radarr

Movies. Add one and Radarr searches the indexers, grabs the best release, and files it into Jellyfin's Movies library. REST API at `$RADARR_URL/api/v3/`, JSON in and out.

```bash
H="X-Api-Key: $RADARR_API_KEY"
curl -s -H "$H" "$RADARR_URL/api/v3/movie/lookup?term=dune%202021"     # find it: title, year, tmdbId
curl -s -H "$H" "$RADARR_URL/api/v3/qualityprofile"                     # pick a profile id by name
curl -s -X POST -H "$H" -H "Content-Type: application/json" "$RADARR_URL/api/v3/movie" -d '{
  "tmdbId": 438631, "title": "Dune", "qualityProfileId": 4, "rootFolderPath": "/data/media/movies",
  "monitored": true, "addOptions": { "searchForMovie": true } }'
```

Confirm the match (title and year) with the owner when the lookup is ambiguous. Default to the `HD-1080p` profile unless the owner asks for something else.

| Endpoint | What it does |
|---|---|
| `movie` | the library; `movie/{id}` for one, `hasFile` says if it's downloaded |
| `movie/lookup?term=` | search for a movie to add |
| `rootfolder`, `qualityprofile` | where movies go, and quality choices |
| `queue` | what's downloading now, with progress |
| `history` | what was grabbed and imported |
| `command` | POST `{"name": "MoviesSearch", "movieIds": [id]}` to search again |

Never delete with `deleteFiles=true` unless the owner says so in this conversation. Everything else: `$RADARR_URL/api/v3/` per the Radarr API docs.
