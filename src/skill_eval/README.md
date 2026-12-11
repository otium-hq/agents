# Skill evals

Each case asks one agent, through the live gateway on the tower, a question it can only answer by using one of its skills, then checks the reply. These are LLM turns against real services, so they run **on demand only**, never in CI or on deploy. Playbooks checks only the deploy facts: the skills are shipped and the services are reachable.

The cases live in [`cases.yml`](cases.yml), outside `workspaces/`. Playbooks copies the skill folders to the gateway, and the agents must not be able to read the expected answers.

| case | agent | proves |
|---|---|---|
| wger | body | reads the owner's wger profile |
| radarr, sonarr, lidarr, sabnzbd | assistant | reads each media app's folders |
| lazylibrarian | assistant | reads LazyLibrarian's version (expected value taken from the running container's image tag) |
| calendar | assistant | finds an event in the owner's calendar; the event is seeded first and always deleted after |

## Run

Needs ssh to the tower (`skill_eval` in [`cfg.yml`](../../cfg.yml)), `LIFE_OWNER_PASSWORD` in the environment, and the owner's username in `~/.config/otium/cfg.local.yml`, the same file playbooks reads.

```bash
uv run python -m src.skill_eval.run    # from the repo root; ~2 min, exits 1 if any case fails
```
