---
name: sabnzbd
description: See and control the owner's downloads in SABnzbd (HTTP API): queue, progress, speed, pause and resume, history
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl"], "env": ["SABNZBD_URL", "SABNZBD_API_KEY"] },
        "primaryEnv": "SABNZBD_API_KEY",
      },
  }
---

# SABnzbd

The downloader behind Radarr, Sonarr, Lidarr and LazyLibrarian. Use it to answer "how's my download going". To get something new, use those skills instead. One endpoint, `$SABNZBD_URL/api`, with `mode=` in the query string.

```bash
S="$SABNZBD_URL/api?output=json&apikey=$SABNZBD_API_KEY"
curl -s "$S&mode=queue"                     # what's downloading: filename, percentage, timeleft, cat
curl -s "$S&mode=history&limit=10"          # finished or failed, newest first
```

| mode | What it does |
|---|---|
| `queue`, `history&limit=` | what's downloading, and what finished or failed |
| `pause`, `resume` | the whole queue |
| `queue&name=pause&value=<nzo_id>` | one job; `name=resume` resumes it |
| `config&name=speedlimit&value=50` | cap speed at a percentage of the line; `100` removes it |
| `get_config&section=misc` | settings, including `complete_dir` |
| `status` | server connections and disk space |

Don't delete jobs or history unless the owner says so in this conversation.
