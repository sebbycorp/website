---
title: MCP authentication
linkTitle: MCP authentication
description: Authenticate MCP clients on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/mcp-auth/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="MCP authentication" text="Protect an MCP server with OAuth. The Kubernetes tab is the Gateway API setup. The Standalone tab is the configuration-file setup." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes MCP auth setup](/docs/kubernetes/latest/documentation/mcp/auth/setup/). The Standalone tab is the [standalone MCP authentication](/docs/standalone/latest/documentation/mcp/mcp-authn/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/documentation/mcp/auth/setup.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/documentation/mcp/mcp-authn.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
