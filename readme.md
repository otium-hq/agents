# Agents 🦞

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/agents?branch=main&logo=gitlab)
![](https://gitlab.com/otium-hq/agents/badges/main/coverage.svg)
![](https://img.shields.io/badge/3.14.3-gray?logo=python)

## 📖 About

OpenClaw workspaces in `workspaces/`, one per agent, each with only its own skills: Mercury (assistant), Janus (frontdesk), Minerva (mind), Atlas (body) and Vulcan (engineer). homecloud bakes them into its image. Agents think on a hosted model behind the redactor in model-router, or on a local model in Ollama. See the [system](../otium/readme.md) and its [ADRs](../otium/system_adr.md).

## Diagrams

### Components

```plantuml
rectangle openclaw #line.dashed {
    rectangle assistant
    rectangle frontdesk
    rectangle mind
    rectangle body
    rectangle engineer
}
rectangle model_router
person ollama
cloud model_provider

frontdesk -r- assistant: call report
assistant -d- mind
assistant -d- body
assistant -d- engineer
assistant -u- model_router
model_router -u- model_provider: https, redacted
model_router -l- ollama: http
```

> skills: assistant: radarr, sonarr, lidarr, lazylibrarian, sabnzbd, calendar, phone, phone-errand, concerts, email, plaid, privacy, pangram, audiobook · body: wger · engineer: exec on the laptop · frontdesk: none

### Request

```plantuml
actor user
participant element
participant assistant
participant model_router
participant skill
participant service

user -> element: "renew my passport"
element -> assistant: matrix
assistant -> model_router: plan (decision model first, then a chat model)
model_router --> assistant: next step
assistant -> skill: exec
skill -> service: https
service --> assistant: result
assistant --> element: reply
```
