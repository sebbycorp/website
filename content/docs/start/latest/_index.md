---
title: Guides
linkTitle: Latest
description: Install agentgateway, call a model, connect MCP and A2A, and turn on auth, limits, and telemetry. Kubernetes and standalone share each guide.
test: skip
aliases:
  - /docs/start/main/
disableCards: true
prev: false
next: false
sidebar:
  - group: Get started
    items:
      - title: Get started
        page: install
      - title: Helm
        page: helm
  - group: Models
    items:
      - title: OpenAI
        page: llm
      - title: Anthropic
        page: anthropic
      - title: Gemini
        page: gemini
  - group: MCP and agents
    items:
      - title: MCP
        page: mcp
      - title: MCP authentication
        page: mcp-auth
      - title: MCP multiplexing
        page: mcp-multiplex
      - title: A2A
        page: a2a
  - group: Security
    items:
      - title: JWT
        page: jwt
      - title: Rate limiting
        page: rate-limit
      - title: CORS
        page: cors
  - group: Observability
    items:
      - title: Metrics
        page: metrics
      - title: Tracing
        page: tracing
---

{{< landing-hero title="Guides" ui-nav="Routes|Listeners|LLM|MCP|Policies" ui-product="agentgateway" ui-heading="Routes" ui-text="The same guides for Kubernetes and standalone." ui-tiles="Listeners::4|Routes::8|Policies::3" >}}

{{< cards cols="3" >}}
  {{< card title="Get started" path="/latest/install/" icon="terminal" subtitle="Install on Kubernetes, or run the binary." >}}
  {{< card title="Helm" path="/latest/helm/" icon="cube" subtitle="Install the control-plane chart, or the standalone chart." >}}
  {{< card title="OpenAI" path="/latest/llm/" icon="sparkles" subtitle="Send chat requests through the proxy." >}}
{{< /cards >}}

## Models

{{< cards cols="3" >}}
  {{< card title="Anthropic" path="/latest/anthropic/" icon="sparkles" subtitle="Call Claude through the proxy." >}}
  {{< card title="Gemini" path="/latest/gemini/" icon="sparkles" subtitle="Call Gemini through the proxy." >}}
{{< /cards >}}

## MCP and agents

{{< cards cols="3" >}}
  {{< card title="MCP" path="/latest/mcp/" icon="server" subtitle="Connect one tool server." >}}
  {{< card title="MCP authentication" path="/latest/mcp-auth/" icon="lock-closed" subtitle="Require OAuth on an MCP server." >}}
  {{< card title="MCP multiplexing" path="/latest/mcp-multiplex/" icon="collection" subtitle="Federate several MCP servers." >}}
  {{< card title="A2A" path="/latest/a2a/" icon="user-group" subtitle="Route to an agent-to-agent server." >}}
{{< /cards >}}

## Security

{{< cards cols="3" >}}
  {{< card title="JWT" path="/latest/jwt/" icon="key" subtitle="Verify tokens on incoming requests." >}}
  {{< card title="Rate limiting" path="/latest/rate-limit/" icon="clock" subtitle="Cap how fast clients can call." >}}
  {{< card title="CORS" path="/latest/cors/" icon="globe" subtitle="Allow a browser on another origin." >}}
{{< /cards >}}

## Observability

{{< cards cols="3" >}}
  {{< card title="Metrics" path="/latest/metrics/" icon="chart-bar" subtitle="Scrape the Prometheus endpoint." >}}
  {{< card title="Tracing" path="/latest/tracing/" icon="search" subtitle="Export OTLP traces." >}}
{{< /cards >}}

{{< tabs >}}
{{% tab name="Kubernetes" %}}
A control plane in the cluster programs the proxy from Gateway API resources. The rest of that documentation is the [Kubernetes tree](/docs/kubernetes/latest/).
{{% /tab %}}
{{% tab name="Standalone" %}}
You run the binary, a container, or a Helm chart, and the configuration file is the source of truth. The rest of that documentation is the [standalone tree](/docs/standalone/latest/).
{{% /tab %}}
{{< /tabs >}}
