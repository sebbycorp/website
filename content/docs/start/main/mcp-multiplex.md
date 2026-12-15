---
title: MCP multiplexing
linkTitle: MCP multiplexing
description: Federate tools from several MCP servers on Kubernetes or standalone.
test: skip
prev: false
next: false
---

{{< tutorial-banner title="MCP multiplexing" text="One endpoint in front of several MCP servers. Kubernetes uses a virtual MCP backend. Standalone uses the same idea in the configuration file." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes virtual MCP](/docs/kubernetes/main/documentation/mcp/virtual/). The Standalone tab is the [standalone virtual MCP](/docs/standalone/main/integrations/mcp/servers/virtual/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/main/documentation/mcp/virtual.md" section="kubernetes" version="main" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/main/integrations/mcp/servers/virtual.md" section="standalone" version="main" >}}
{{% /tab %}}
{{< /tabs >}}
