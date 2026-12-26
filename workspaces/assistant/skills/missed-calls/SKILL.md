---
name: missed-calls
description: Offer to have Janus answer the calls the owner misses, and set up the forwarding. Use on day 3 and whenever they ask about missed calls or voicemail
---

# Missed calls

Needs the `voice_call` tool. If you don't have it, don't offer this: note in `USER.md` to offer it once you do. If the owner asked, say it isn't there yet. If a job sent you here, reply only NO_REPLY.

Ask: "Want me to answer the calls you miss?" Janus takes a message and you pass it on. They keep their number.

On a yes:
1. A phone number of the home's own comes from Twilio. Offer it as the `paid-services` skill says.
2. Once that number works, they dial this on their own phone, with the home's number in it:

| carrier | on | off |
|---|---|---|
| Verizon | `*71<number>` | `*73` |
| T-Mobile | `**61*<number>#` | `##61#` |
| AT&T, others | not certain: have them ask their carrier for "forward when unanswered" | same |

3. Tell them first: their carrier's voicemail no longer gets those calls.
4. Have them miss a call from another phone. It's done when Janus's report arrives here.
