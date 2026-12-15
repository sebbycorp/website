---
title: "Documentation"
linkTitle: "Docs"
description: Install agentgateway and route HTTP, LLM, MCP, and A2A traffic. Kubernetes and standalone are two ways to run the same proxy.
toc: false
menu:
  main:
    weight: 3
    identifier: docs
cascade:
  type: docs
test: skip
disableCards: true
prev: false
next: false
sidebar:
  - group: Get started
    items:
      - title: Get started
        page: start/latest/install
      - title: Helm
        page: start/latest/helm
  - group: Models
    items:
      - title: OpenAI
        page: start/latest/llm
      - title: Anthropic
        page: start/latest/anthropic
      - title: Gemini
        page: start/latest/gemini
  - group: MCP and agents
    items:
      - title: MCP
        page: start/latest/mcp
      - title: MCP authentication
        page: start/latest/mcp-auth
      - title: MCP multiplexing
        page: start/latest/mcp-multiplex
      - title: A2A
        page: start/latest/a2a
  - group: Security
    items:
      - title: JWT
        page: start/latest/jwt
      - title: Rate limiting
        page: start/latest/rate-limit
      - title: CORS
        page: start/latest/cors
  - group: Observability
    items:
      - title: Metrics
        page: start/latest/metrics
      - title: Tracing
        page: start/latest/tracing
---

{{< docs-home >}}
