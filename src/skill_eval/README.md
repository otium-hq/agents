# Skill evals

Whole conversations with an agent, on a real model, in a home that's made for the test and thrown away after it. They take minutes and a graphics card, so they run **on demand only**, never in CI or on deploy. homecloud's own checks cover the rest: the skills are shipped and the services are reachable.

[`conversations.yml`](conversations.yml) holds conversations of the first week. The runner has each one in a fresh OpenClaw with the config homecloud makes, in a container called `otium-conversations`. The web in it is made up, [`sites.yml`](sites.yml): nothing reaches the internet, and a search finds nothing. It never touches a real home, publishes no port, and is deleted after each try, also when the run is stopped.

```bash
uv run python -m src.skill_eval.converse FILES OUT http://127.0.0.1:PORT/v1 MODEL container:MODEL_CONTAINER
```

- `FILES`: `openclaw.json` with the `browser` part, `secrets.json` with made-up values, and `plugins/`, with the search one asking over http, or the made-up web can't answer it.
- `OUT`: `tries.jsonl`, one line per try, and everything that happened in each try. A rerun carries on where it stopped.
- The last word is docker's network. `container:NAME` shares the model's own, so OpenClaw reaches it at 127.0.0.1.

With every new OpenClaw, and when homecloud's config changes, first record one chat message's request in a real home with made-up data and one in a run. Every line this prints is something the run doesn't measure:

```bash
uv run python -m src.skill_eval.compare REAL.json MINE.json
```

`failed` lists what code can check: files, jobs, tool calls, web forms that were sent, and a few words. A check that starts with `never` fails the whole test when it breaks once, in any round; the others count as a rate. An empty list isn't a pass yet: a person still reads the wording against `right` and `wrong`. Conversations that need a made-up tool aren't run yet.
