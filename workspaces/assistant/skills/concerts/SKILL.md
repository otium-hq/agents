---
name: concerts
description: Find upcoming concerts near the owner (Chicago, ~50 mi) for an artist and add them to their Personal calendar (Radicale/CalDAV)
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["python3", "curl", "date"], "env": ["CALDAV_URL", "CALDAV_USER", "CALDAV_PASSWORD", "CALENDAR_TZ"] },
        "primaryEnv": "CALDAV_PASSWORD",
      },
  }
---

# Concerts

Lidarr has no concert/tour API (its metadata is MusicBrainz releases only). Concert dates come from Ticketmaster's public search page; the script below parses the embedded event state and filters by distance from the owner's location (Chicago: 41.9, -87.6, 50-mile radius so suburban venues count).

```bash
python3 - 41.9 -87.6 50 "ARTIST NAME" <<'PY'
import json, math, re, sys, urllib.parse, urllib.request
lat, lon, radius, artist = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
url = "https://www.ticketmaster.com/search?q=" + urllib.parse.quote(artist)
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"})
html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
state = json.loads(re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>', html, re.S).group(1))["props"]["pageProps"]["initialReduxState"]
def miles(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c); dp, dl = math.radians(c-a), math.radians(d-b)
    return 2*3958.8*math.asin(math.sqrt(math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2))
out, seen = [], set()
for k, v in state["api"]["queries"].items():
    if not k.startswith("searchEvents"): continue
    for ev in v.get("data", {}).get("events", []):
        if ev.get("id") in seen or ev.get("cancelled"): continue
        seen.add(ev.get("id")); ven = ev.get("venue") or {}
        try: dist = miles(lat, lon, float(ven["latitude"]), float(ven["longitude"]))
        except Exception: continue
        if dist <= radius:
            out.append({"title": ev.get("title"), "start": ev.get("dates", {}).get("startDate"), "venue": ven.get("name"), "city": ven.get("city"), "state": ven.get("state"), "miles": round(dist, 1), "url": ev.get("url")})
print(json.dumps(sorted(out, key=lambda e: e["start"] or ""), indent=2))
PY
```

Run the lookup from the laptop node (`exec` with `host:"node", node:"laptop"`): Ticketmaster returns HTTP 403 to the gateway host. Filter out tribute bands unless the owner asked for them, and only book events in the future. For each real show, add one event to the owner's Personal calendar with the `calendar` skill: SUMMARY `<artist> — <venue>`, LOCATION `<venue>, <city>, <state>`, DESCRIPTION with the Ticketmaster URL, DTSTART from `start` (convert to UTC as-is), DTEND +3h. Do not re-book a concert already in the calendar (compare SUMMARY/LOCATION). If the artist is not in Lidarr yet and the owner asked to add them: add via the `lidarr` skill with monitor none, monitor the latest album, then POST `AlbumSearch`.

