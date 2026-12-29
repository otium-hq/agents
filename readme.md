# Agents 🦞

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/agents?branch=main&logo=gitlab)
![](https://gitlab.com/otium-hq/agents/badges/main/coverage.svg)
![](https://img.shields.io/badge/3.14.3-gray?logo=python)

## 📖 About

OpenClaw workspaces in `workspaces/`, one per agent, each with only its own skills: Mercury (assistant), Janus (frontdesk), Minerva (mind), Atlas (body) and Vulcan (engineer). homecloud bakes them into its image. Agents think on a hosted model behind the redactor in model-router, or on a local model in Ollama. See the [system](../otium/readme.md) and its [ADRs](../otium/system_adr.md).

## Diagrams

### Components

```mermaid
flowchart TD
    subgraph openclaw
        frontdesk
        assistant
        mind
        body
        finance
        engineer
    end

    frontdesk -- call report --> assistant
    assistant --> mind
    assistant --> body
    assistant --> finance
    assistant --> engineer

    assistant --> model_router
    model_router -- http --> llama_cpp
    model_router -- https, redacted --> model_provider
```

> skills: assistant: backup, missed-calls, paid-services, calendar, phone, phone-errand, concerts, email, plaid, privacy, pangram, audiobook · body: wger · engineer: exec on the laptop · frontdesk: none

### Request

```mermaid
sequenceDiagram
    actor user
    participant element
    participant assistant
    participant model_router
    participant skill
    participant service

    user ->> element: "renew my passport"
    element ->> assistant: matrix
    assistant ->> model_router: plan (decision model first, then a chat model)
    model_router -->> assistant: next step
    assistant ->> skill: exec
    skill ->> service: https
    service -->> assistant: result
    assistant -->> element: reply
```
