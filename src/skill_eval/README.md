# Skill evals

Each case asks one agent, through the live gateway on the home server, a question it can only answer by using one of its skills, then checks the reply. These are LLM turns against real services, so they run **on demand only**, never in CI or on deploy. The home server's own checks cover the deploy facts: the skills are shipped and the services are reachable.

The conversations of the first week have [a runner of their own](#conversations).

The cases live in [`cases.yml`](cases.yml), outside `workspaces/`. Only the skill folders reach the gateway, and the agents must not be able to read the expected answers.

| case | agent | proves |
|---|---|---|
| wger | body | reads the owner's wger profile |
| calendar | assistant | finds an event in the owner's calendar; the event is seeded first and always deleted after |
| phone | assistant | changes the phone's screen timeout through `phone sudo`, then puts it back |


Each run uses a fresh session, so an agent can't answer from a previous run's history. A reply only counts if the turn also ran at least one command that exited 0. Some skill texts quote the expected value in an example, so the right text alone doesn't prove the skill was used. Each prompt names exactly one field: a root folder has both a `name` (`music`) and a `path` (`/data/media/music`), and an unpinned "that value" let the agent pick either.

A phone case adds `restore` ([`phone.py`](phone.py)). It checks only that Mercury changes the setting and puts it back, not which command he used:
1. A Mercury turn runs `settings get <setting>`. The value comes from that command's own output in the trajectory, not from his reply.
2. The case turn asks for the change.
3. A second read must equal `expect`, or the case fails.
4. A last turn always asks Mercury to set the original value back, even if the case failed. A third read must show the original, or the run fails loudly.

Phone commands run under OpenClaw's defaults, with no review.

While `phone sudo` isn't connected to the gateway, the case logs SKIP without a single turn, and a skip doesn't fail the run.

## Run

Needs ssh to the home server (`skill_eval` in [`cfg.yml`](../../cfg.yml)), `LIFE_OWNER_PASSWORD` in the environment, and the owner's username in `~/.config/otium/cfg.local.yml`.

```bash
uv run python -m src.skill_eval.run    # from the repo root; ~2 min, exits 1 if any case fails
```

## Conversations

[`conversations.yml`](conversations.yml) holds conversations of the first week. The runner has each one in a fresh OpenClaw with the config homecloud makes, in a container called `otium-conversations`. It never touches a real home, publishes no port, and is deleted after each try, also when the run is stopped.

```bash
uv run python -m src.skill_eval.converse FILES OUT http://127.0.0.1:PORT/v1 MODEL container:MODEL_CONTAINER
```

- `FILES`: `openclaw.json`, `secrets.json` with made-up values, and `plugins/`.
- `OUT`: `tries.jsonl`, one line per try, and everything that happened in each try. A rerun carries on where it stopped.
- The last word is docker's network. `container:NAME` shares the model's own, so OpenClaw reaches it at 127.0.0.1.

`failed` lists what code can check: files, jobs, tool calls and a few words. An empty list isn't a pass yet: a person still reads the wording against `right` and `wrong`. Conversations that need a made-up tool aren't run yet.
