---
name: lidarr
description: Find, add and track music artists and albums for the owner's library in Lidarr (REST API); downloads go through SABnzbd and land in Navidrome
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["LIDARR_URL", "LIDARR_API_KEY"] },
        "primaryEnv": "LIDARR_API_KEY",
      },
  }
---

# Lidarr

Music, by artist. Add an artist and Lidarr grabs their albums and files them into the music library Navidrome serves. REST API at `$LIDARR_URL/api/v1/`, JSON in and out.

```bash
H="X-Api-Key: $LIDARR_API_KEY"
curl -s -H "$H" "$LIDARR_URL/api/v1/artist/lookup?term=radiohead"      # find them: artistName, foreignArtistId
curl -s -H "$H" "$LIDARR_URL/api/v1/qualityprofile"                     # Any, Lossless, Standard
curl -s -H "$H" "$LIDARR_URL/api/v1/metadataprofile"                    # which release types count
curl -s -X POST -H "$H" -H "Content-Type: application/json" "$LIDARR_URL/api/v1/artist" -d '{
  "foreignArtistId": "a74b1b7f-71a5-4011-9441-d0b5e4122711", "artistName": "Radiohead",
  "qualityProfileId": 3, "metadataProfileId": 1, "rootFolderPath": "/data/media/music",
  "monitored": true, "addOptions": { "monitor": "all", "searchForMissingAlbums": true } }'
```

Default to the `Standard` quality and metadata profiles. For one album only, add the artist with `"monitor": "none"`, then find the album in `album?artistId=`, set it monitored with PUT `album/monitor` `{"albumIds": [id], "monitored": true}`, and POST `command` `{"name": "AlbumSearch", "albumIds": [id]}`.

| Endpoint | What it does |
|---|---|
| `artist`, `album?artistId=` | the library |
| `artist/lookup?term=`, `album/lookup?term=` | search to add |
| `queue` | what's downloading now, with progress |
| `wanted/missing` | monitored albums not yet downloaded |

Never delete with `deleteFiles=true` unless the owner says so in this conversation. Everything else: `$LIDARR_URL/api/v1/` per the Lidarr API docs.
