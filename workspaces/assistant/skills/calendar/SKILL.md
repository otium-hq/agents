---
name: calendar
description: Read and book the owner's appointments in their Personal calendar on Radicale (CalDAV); syncs to their phone
metadata:
  {
    "openclaw":
      {
        "requires": { "bins": ["curl", "date"], "env": ["CALDAV_URL", "CALDAV_USER", "CALDAV_PASSWORD", "CALENDAR_TZ"] },
        "primaryEnv": "CALDAV_PASSWORD",
      },
  }
---

# Calendar

The owner's Personal calendar. `$CALDAV_URL` is the calendar itself; each event is one `.ics` file in it. Times are stored in UTC and the owner lives in `$CALENDAR_TZ`.

```bash
A="$CALDAV_USER:$CALDAV_PASSWORD"
utc() { date -u -d "TZ=\"$CALENDAR_TZ\" $1" +%Y%m%dT%H%M%SZ; }   # utc "2026-12-10 14:00" → 20261210T200000Z

# what's on, between two moments (owner's local time)
curl -s -u "$A" -X REPORT -H 'Depth: 1' -H 'Content-Type: application/xml' "$CALDAV_URL" --data "
<c:calendar-query xmlns:d=\"DAV:\" xmlns:c=\"urn:ietf:params:xml:ns:caldav\"><d:prop><d:getetag/><c:calendar-data/></d:prop>
<c:filter><c:comp-filter name=\"VCALENDAR\"><c:comp-filter name=\"VEVENT\">
<c:time-range start=\"$(utc '2026-12-10 00:00')\" end=\"$(utc '2026-12-17 00:00')\"/></c:comp-filter></c:comp-filter></c:filter></c:calendar-query>"

# book: one file per event, named by its UID; If-None-Match keeps it from overwriting another
uid="$(date +%s)-$RANDOM"
printf 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//OTIUM//assistant//EN\r\nBEGIN:VEVENT\r\nUID:%s\r\nDTSTAMP:%s\r\nDTSTART:%s\r\nDTEND:%s\r\nSUMMARY:%s\r\nLOCATION:%s\r\nDESCRIPTION:%s\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n' \
  "$uid" "$(date -u +%Y%m%dT%H%M%SZ)" "$(utc '2026-12-10 14:00')" "$(utc '2026-12-10 15:00')" \
  "Dentist" "123 Main St" "Booked by phone; self-pay quote 120 USD" \
| curl -s -w '%{http_code}\n' -u "$A" -X PUT -H 'Content-Type: text/calendar' -H 'If-None-Match: *' --data-binary @- "$CALDAV_URL$uid.ics"

curl -s -u "$A" "$CALDAV_URL$uid.ics"                  # read one back
curl -s -u "$A" -X DELETE "$CALDAV_URL$uid.ics"        # cancel
```

The REPORT answer is XML; each `<d:href>` names an event's file and its `calendar-data` holds the event. Times in it are UTC: convert to `$CALENDAR_TZ` before telling the owner.

| Status | Meaning |
|---|---|
| `201` | booked |
| `204`, `200` | changed or deleted |
| `412` | that UID already exists; pick another |
| `401`, `403` | wrong login, or a path outside the owner's calendar |

To move an event, GET it, change `DTSTART`/`DTEND` (and bump `DTSTAMP`), and PUT it back to the same href without `If-None-Match`.

Check the calendar for clashes before booking, and tell the owner what you booked: what, when in their time, where. Escape commas, semicolons and backslashes in text fields with a backslash, and keep each field on one line. Only delete events the owner asked to cancel in this conversation.
