---
title: "Documentation"
linkTitle: "Docs"
description: Install agentgateway and route HTTP, LLM, MCP, and A2A traffic. Kubernetes and standalone are two ways to run the same proxy.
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

{{< landing-hero title="Run agentgateway" ui-nav="Routes|Listeners|LLM|MCP|Policies" ui-product="agentgateway" ui-heading="Routes" ui-text="HTTP, gRPC, LLM, MCP, and A2A through one proxy." ui-tiles="Listeners::4|Routes::8|Policies::3" >}}

{{< cards cols="3" >}}
  {{< card title="Get started" path="/start/latest/install/" icon="terminal" subtitle="Install on Kubernetes, or run the binary." >}}
  {{< card title="Helm" path="/start/latest/helm/" icon="cube" subtitle="Install the control-plane chart, or the standalone chart." >}}
  {{< card title="OpenAI" path="/start/latest/llm/" icon="sparkles" subtitle="Send chat requests through the proxy." >}}
{{< /cards >}}

> [!TIP]
> Want an AI coding assistant to set up agentgateway? <a href="/docs/standalone/latest/documentation/quickstart/ai-assistant/">Install the standalone skill</a> for standalone configuration, including a standalone process hosted in Kubernetes, or <a href="/docs/kubernetes/latest/documentation/quickstart/ai-assistant/">the Kubernetes skill</a> for the controller and Gateway API. Agents can discover both skills at <a href="https://agentgateway.dev/.well-known/agent-skills/index.json">the skill index</a>.

## Deployment

The same guides cover both ways of running agentgateway. The switch is remembered in this browser on every guide.

## Models

{{< cards cols="3" >}}
  {{< card title="OpenAI" path="/start/latest/llm/" icon="sparkles" subtitle="Chat completions through the proxy." >}}
  {{< card title="Anthropic" path="/start/latest/anthropic/" icon="sparkles" subtitle="Call Claude through the proxy." >}}
  {{< card title="Gemini" path="/start/latest/gemini/" icon="sparkles" subtitle="Call Gemini through the proxy." >}}
{{< /cards >}}

## MCP and agents

{{< cards cols="3" >}}
  {{< card title="MCP" path="/start/latest/mcp/" icon="server" subtitle="Connect one tool server." >}}
  {{< card title="MCP authentication" path="/start/latest/mcp-auth/" icon="lock-closed" subtitle="Require OAuth on an MCP server." >}}
  {{< card title="MCP multiplexing" path="/start/latest/mcp-multiplex/" icon="collection" subtitle="Federate several MCP servers." >}}
  {{< card title="A2A" path="/start/latest/a2a/" icon="user-group" subtitle="Route to an agent-to-agent server." >}}
{{< /cards >}}

## Security

{{< cards cols="3" >}}
  {{< card title="JWT" path="/start/latest/jwt/" icon="key" subtitle="Verify tokens on incoming requests." >}}
  {{< card title="Rate limiting" path="/start/latest/rate-limit/" icon="clock" subtitle="Cap how fast clients can call." >}}
  {{< card title="CORS" path="/start/latest/cors/" icon="globe" subtitle="Allow a browser on another origin." >}}
{{< /cards >}}

## Observability

{{< cards cols="3" >}}
  {{< card title="Metrics" path="/start/latest/metrics/" icon="chart-bar" subtitle="Scrape the Prometheus endpoint." >}}
  {{< card title="Tracing" path="/start/latest/tracing/" icon="search" subtitle="Export OTLP traces." >}}
{{< /cards >}}

{{< tabs >}}
{{% tab name="Kubernetes" %}}
A control plane in the cluster programs the proxy from Gateway API resources. Everything else for this deployment is in the [Kubernetes documentation](/docs/kubernetes/latest/).
{{% /tab %}}
{{% tab name="Standalone" %}}
You run the binary, a container, or a Helm chart, and the configuration file is the source of truth. Everything else for this deployment is in the [standalone documentation](/docs/standalone/latest/).
{{% /tab %}}
{{< /tabs >}}
