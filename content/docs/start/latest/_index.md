---
title: Guides
linkTitle: Guides
description: Install agentgateway, call OpenAI, and connect an MCP server, on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/
  - /docs/start/main/
disableCards: true
prev: false
next: false
sidebarHidden: true
---

{{< landing-hero title="Guides" ui-nav="Routes|Listeners|LLM|MCP|Policies" ui-product="agentgateway" ui-heading="Routes" ui-text="The same three guides for Kubernetes and standalone." ui-tiles="Listeners::4|Routes::8|Policies::3" >}}

{{< cards cols="3" >}}
  {{< card title="Get started" path="/latest/install/" icon="terminal" subtitle="Install on Kubernetes, or run the binary." >}}
  {{< card title="OpenAI" path="/latest/llm/" icon="sparkles" subtitle="Send chat requests through the proxy." >}}
  {{< card title="MCP" path="/latest/mcp/" icon="server" subtitle="Connect a tool server on either deployment." >}}
{{< /cards >}}

{{< tabs >}}
{{% tab name="Kubernetes" %}}
A control plane in the cluster programs the proxy from Gateway API resources. The rest of that documentation is the [Kubernetes tree](/docs/kubernetes/latest/).
{{% /tab %}}
{{% tab name="Standalone" %}}
You run the binary, a container, or a Helm chart, and the configuration file is the source of truth. The rest of that documentation is the [standalone tree](/docs/standalone/latest/).
{{% /tab %}}
{{< /tabs >}}
