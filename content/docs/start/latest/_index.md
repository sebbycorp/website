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

Each guide has a Kubernetes tab and a standalone tab. The choice is remembered in this browser.

<ul class="agw-guide-list">
  <li><a href="{{< relref "install" >}}">Get started</a><span>Install the binary, or the control plane.</span></li>
  <li><a href="{{< relref "helm" >}}">Helm</a><span>The control-plane chart, or the standalone chart.</span></li>
  <li><a href="{{< relref "llm" >}}">OpenAI</a><span>Send a chat request through the proxy.</span></li>
  <li><a href="{{< relref "anthropic" >}}">Anthropic</a><span>Call Claude through the proxy.</span></li>
  <li><a href="{{< relref "gemini" >}}">Gemini</a><span>Call Gemini through the proxy.</span></li>
  <li><a href="{{< relref "mcp" >}}">MCP</a><span>Connect one tool server.</span></li>
  <li><a href="{{< relref "mcp-auth" >}}">MCP authentication</a><span>Require OAuth on an MCP server.</span></li>
  <li><a href="{{< relref "a2a" >}}">A2A</a><span>Route to an agent-to-agent server.</span></li>
  <li><a href="{{< relref "jwt" >}}">JWT</a><span>Verify tokens on incoming requests.</span></li>
  <li><a href="{{< relref "metrics" >}}">Metrics</a><span>Scrape the Prometheus endpoint.</span></li>
  <li><a href="{{< relref "tracing" >}}">Tracing</a><span>Export OTLP traces.</span></li>
</ul>

{{< tabs >}}
{{% tab name="Kubernetes" %}}
A control plane in the cluster programs the proxy from Gateway API resources. The rest of that documentation is the [Kubernetes tree](/docs/kubernetes/latest/).
{{% /tab %}}
{{% tab name="Standalone" %}}
You run the binary, a container, or a Helm chart, and the configuration file is the source of truth. The rest of that documentation is the [standalone tree](/docs/standalone/latest/).
{{% /tab %}}
{{< /tabs >}}
