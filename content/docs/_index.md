---
title: "Documentation"
linkTitle: "Docs"
description: Install agentgateway and route HTTP, LLM, and MCP traffic. Kubernetes and standalone are two ways to run the same proxy.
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
---

{{< landing-hero title="Run agentgateway" ui-nav="Routes|Listeners|LLM|MCP|Policies" ui-product="agentgateway" ui-heading="Routes" ui-text="HTTP, gRPC, LLM, MCP, and A2A through one proxy." ui-tiles="Listeners::4|Routes::8|Policies::3" >}}

{{< cards cols="3" >}}
  {{< card title="Get started" path="/start/latest/install/" icon="terminal" subtitle="Install on Kubernetes, or run the binary." >}}
  {{< card title="OpenAI" path="/start/latest/llm/" icon="sparkles" subtitle="Send chat requests through the proxy." >}}
  {{< card title="MCP" path="/start/latest/mcp/" icon="server" subtitle="Connect a tool server on either deployment." >}}
{{< /cards >}}

> [!TIP]
> Want an AI coding assistant to set up agentgateway? <a href="/docs/standalone/latest/documentation/quickstart/ai-assistant/">Install the standalone skill</a> for standalone configuration, including a standalone process hosted in Kubernetes, or <a href="/docs/kubernetes/latest/documentation/quickstart/ai-assistant/">the Kubernetes skill</a> for the controller and Gateway API. Agents can discover both skills at <a href="https://agentgateway.dev/.well-known/agent-skills/index.json">the skill index</a>.

## Deployment

The same guides cover both ways of running agentgateway. The switch is remembered in this browser, including on the OpenAI and MCP guides.

{{< tabs >}}
{{% tab name="Kubernetes" %}}
A control plane in the cluster programs the proxy from Gateway API resources. Everything else for this deployment is in the [Kubernetes documentation](/docs/kubernetes/latest/).
{{% /tab %}}
{{% tab name="Standalone" %}}
You run the binary, a container, or a Helm chart, and the configuration file is the source of truth. Everything else for this deployment is in the [standalone documentation](/docs/standalone/latest/).
{{% /tab %}}
{{< /tabs >}}
