# Agents 🦞

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/agents?branch=main&logo=gitlab)
![](https://gitlab.com/otium-hq/agents/badges/main/coverage.svg)
![](https://img.shields.io/badge/3.14.3-gray?logo=python)

## 📖 About

OpenClaw workspaces in `workspaces/`, one per agent (main, mind, body, engineer, assistant), plus the skills they call. `playbooks` ships them to the gateway. Models run locally on the mini PC. See the [system](../otium/readme.md) and its [ADRs](../otium/system_adr.md).

## Diagrams

```plantuml
rectangle openclaw #line.dashed {
    rectangle main
    rectangle mind
    rectangle body
    rectangle engineer
    rectangle assistant
}
collections skills
person ollama

main -l- ollama: http
main -d- mind
main -d- body
main -d- engineer
main -d- assistant
assistant -d- skills
```
> skills: arr, concerts, email, plaid, privacy, pangram, audiobook

### Request

```plantuml
actor user
participant element
participant main
participant assistant
participant skill
participant service

user -> element: "renew my passport"
element -> main: matrix
main -> assistant: delegate
assistant -> skill: exec
skill -> service: https
service --> assistant: result
assistant --> element: reply
```
