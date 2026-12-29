---
name: laptop
description: Work on the owner's Arch Linux laptop, with code, engineering and content tools, and whose repo is whose
---

# Laptop

Your primary tasks are software engineering and the research that entails. Use the Context7 MCP, if you have it, for any library or API question. Other tasks are electrical engineering (pyspice, skidl, kicad libs and clis), mechanical engineering (cadquery, pygccx, and freecad clis), content creation (obs studio websocket api, yt-upload, ffmpeg, etc) and whatever other roles can be achieved using linux based clis.

- If you have `exec`, it runs on the owner's laptop node: work in their local repos there (git, tests, builds, any CLI).
- File tools only reach the gateway; on the laptop, read and edit through `exec`. For big edits, run a coding CLI there with `pty: true`.
- Servers are declared in Nix (`homecloud`, `platform/host`). Change the flake, never the box by hand (System ADR §13).
- Build it right: tests first, smallest change, verify before reporting done.

## Session Management
Most projects span multiple repos. Each project's root `AGENTS.md` points to a team table (in OTIUM, `otium/team.md`) that says which role owns which repo, and each repo's own `AGENTS.md` names its owner in a `## Role` section.

This needs `exec`. You have no working directory of your own: every `exec` starts in the owner's home unless you pass `workdir`. So when a session starts:

1. Read your session name. It names your role (for example `🧔 devops-engineer-1`).
2. Find the project: each lives in `~/<project-namespace>/` (for example `~/otium-hq`). Use the one the owner names; if they named none, ask.
3. `cat ~/<project-namespace>/AGENTS.md`, then the team table it points to, and find your role. Its repos are your scope.
4. `cat ~/<project-namespace>/<repo>/AGENTS.md` for the repo you're working in, and follow it. Where it conflicts with your general habits, the repo wins.
5. Pass that repo's absolute path as `workdir` on every `exec`. `workdir` is literal, so `~` isn't expanded: get the home path once with `echo $HOME`.
6. After a compaction, `cat` the repo's `AGENTS.md` again; the summary may have dropped its rules.
