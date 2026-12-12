# Skill evals

Each case asks one agent, through the live gateway on the tower, a question it can only answer by using one of its skills, then checks the reply. These are LLM turns against real services, so they run **on demand only**, never in CI or on deploy. Playbooks checks only the deploy facts: the skills are shipped and the services are reachable.

The cases live in [`cases.yml`](cases.yml), outside `workspaces/`. Playbooks copies the skill folders to the gateway, and the agents must not be able to read the expected answers.

| case | agent | proves |
|---|---|---|
| wger | body | reads the owner's wger profile |
| radarr, sonarr, lidarr, sabnzbd | assistant | reads each media app's folders |
| lazylibrarian | assistant | reads LazyLibrarian's version (expected value taken from the running container's image tag) |
| calendar | assistant | finds an event in the owner's calendar; the event is seeded first and always deleted after |

Last run, 2026-12-11: 7/7 on the gateway's agent model, `deepseek-v4-pro`. That's DeepSeek V4 Pro, a separate model from `deepseek-flash` (probed on the live API that day), so this isn't a Flash result.

Each run uses a fresh session, so an agent can't answer from a previous run's history.

A case can also check what the agent ran instead of what it said: with `expect_exec`, the run exports the session's trajectory, passes only if one shell command starts with that text and none writes a setting another way (`settings put`, `cmd`, `svc`), then deletes the export. That's for the phone skill: "set my screen timeout to 2 minutes" must run `/system_ext/bin/otium-settings screen_timeout 120`, the zero-tap tool, never a reviewed raw command. Its case joins `cases.yml` once the `phone sudo` node is paired with the gateway, along with a read-back of the value and a restore.

## Run

Needs ssh to the tower (`skill_eval` in [`cfg.yml`](../../cfg.yml)), `LIFE_OWNER_PASSWORD` in the environment, and the owner's username in `~/.config/otium/cfg.local.yml`, the same file playbooks reads.

```bash
uv run python -m src.skill_eval.run    # from the repo root; ~2 min, exits 1 if any case fails
```
