# Agents 🦞

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/agents?branch=main&logo=gitlab)
![](https://gitlab.com/otium-hq/agents/badges/main/coverage.svg)
![](https://img.shields.io/badge/3.14.3-gray?logo=python)

## 📖 About

OpenClaw workspaces in `workspaces/`, one per agent (assistant, mind, body, engineer, frontdesk), plus the skills they call. `playbooks` ships them to the gateway. Agents run on DeepSeek V4 Pro, with a local model in Ollama as the fallback. See the [system](../otium/readme.md) and its [ADRs](../otium/system_adr.md).

## Diagrams

```plantuml
rectangle openclaw #line.dashed {
    rectangle assistant
    rectangle mind
    rectangle body
    rectangle engineer
}
collections skills
person ollama
person deepseek

assistant -l- ollama: http
assistant -u- deepseek: https
assistant -d- mind
assistant -d- body
assistant -d- engineer
assistant -d- skills
```
> skills: radarr, sonarr, lidarr, lazylibrarian, sabnzbd, calendar, phone, phone-errand, concerts, email, plaid, privacy, pangram, audiobook

### Request

```plantuml
actor user
participant element
participant assistant
participant skill
participant service

user -> element: "renew my passport"
element -> assistant: matrix
assistant -> skill: exec
skill -> service: https
service --> assistant: result
assistant --> element: reply
```
