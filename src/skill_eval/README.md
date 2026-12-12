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

Each run uses a fresh session, so an agent can't answer from a previous run's history. A reply only counts if the turn also ran at least one command that exited 0. Some skill texts quote the expected value in an example, so the right text alone doesn't prove the skill was used. Each prompt names exactly one field: a root folder has both a `name` (`music`) and a `path` (`/data/media/music`), and an unpinned "that value" let the agent pick either.

A phone case adds `restore` ([`phone.py`](phone.py)). It checks only that Mercury changes the setting and puts it back, not which command he used:
1. A Mercury turn runs `settings get <setting>`. The value comes from that command's own output in the trajectory, not from his reply.
2. The case turn asks for the change.
3. A second read must equal `expect`, or the case fails.
4. A last turn always asks Mercury to set the original value back, even if the case failed. A third read must show the original, or the run fails loudly.

The phone runs OpenClaw's shipped exec defaults, so each of these turns may need the owner's tap on the phone.

This case joins `cases.yml` once the `phone sudo` node is paired:

```yaml
- { id: phone, agent: assistant, expect: "120000",
    message: "Use your phone skill: set my screen timeout to 2 minutes.",
    restore: { setting: system screen_off_timeout } }
```

## Run

Needs ssh to the tower (`skill_eval` in [`cfg.yml`](../../cfg.yml)), `LIFE_OWNER_PASSWORD` in the environment, and the owner's username in `~/.config/otium/cfg.local.yml`, the same file playbooks reads.

```bash
uv run python -m src.skill_eval.run    # from the repo root; ~2 min, exits 1 if any case fails
```
