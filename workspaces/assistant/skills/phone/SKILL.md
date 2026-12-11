---
name: phone
description: Change the owner's phone settings (wifi, bluetooth, do not disturb, airplane mode, brightness, screen timeout, font size) and run other root commands on it, through the "phone sudo" node
---

# Phone

The owner's Android phone is the `phone sudo` node. Always pass `node: "phone sudo"` to `exec`: other nodes are connected too, and a command left without a node runs somewhere else.

## Settings: always `otium-settings`

For these seven settings, run `otium-settings` and nothing else. It is the only command that runs on the phone instantly, without review or a tap from the owner. Never use `settings put`, `cmd`, `svc` or a script for them.

Run it as one bare command: the absolute path, then exactly two arguments. No `sh -c`, pipes, `&&`, `;`, quotes or a second command.

```
/system_ext/bin/otium-settings <name> <value>
```

| owner says | name | value |
|---|---|---|
| wifi on / off | `wifi` | `on`, `off` |
| bluetooth on / off | `bluetooth` | `on`, `off` |
| do not disturb, silence notifications | `dnd` | `on`, `off` |
| airplane mode | `airplane` | `on`, `off` |
| brightness, dim / brighten the screen | `brightness` | integer `0`–`255` (also turns adaptive brightness off) |
| screen timeout, how long the screen stays on | `screen_timeout` | seconds, `15`–`1800` |
| font size, text size | `font_scale` | `0.85`–`2.0`, as `1`, `1.15`, `1.3` |

Convert what the owner says into a value: "2 minutes" → `120`, "half brightness" → `128`, "a bit bigger text" → `1.15`. A value out of range: tell the owner the range; don't clamp silently.

- Exit 0: done. Say so in a few words.
- Exit 2: refused, and nothing ran. Tell the owner stderr's reason. Don't retry with a variant or another command.
- Exit 1: the phone's own command failed. Tell the owner.
- Wifi and bluetooth apply a moment later, so don't re-check them straight away.

## Anything else on the phone

Everything else (reading phone state, apps, location, hotspot, private DNS, adb, anything outside the table) runs as a normal `exec` on `phone sudo`: one command, no chains. It goes through review, and the owner may get a confirmation prompt on the phone before it runs. Tell the owner to expect it for anything that changes the phone. Reads such as `dumpsys battery` or `getprop` usually run straight away.

Never read the phone's accounts, keys, wifi passwords or root grants, and never send phone data off the phone. Review denies those, and asking again in other words doesn't change that.
