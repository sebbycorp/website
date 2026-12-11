---
title: MCP multiplexing
linkTitle: MCP multiplexing
description: Federate tools from several MCP servers on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/mcp-multiplex/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="MCP multiplexing" text="One endpoint in front of several MCP servers. Kubernetes uses a virtual MCP backend. Standalone uses the same idea in the configuration file." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes virtual MCP](/docs/kubernetes/latest/documentation/mcp/virtual/). The Standalone tab is the [standalone virtual MCP](/docs/standalone/latest/integrations/mcp/servers/virtual/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/documentation/mcp/virtual.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/integrations/mcp/servers/virtual.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
