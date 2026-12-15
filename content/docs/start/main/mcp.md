---
title: MCP
linkTitle: MCP
description: Connect an MCP server through agentgateway on Kubernetes or standalone.
test: skip
prev: false
next: false
---

{{< tutorial-banner title="MCP" text="Connect a tool server. On Kubernetes the server is a static Backend. On standalone it is a streamable HTTP server in the configuration file." cta="Connect" anchor="connect" art="logo" >}}

<div id="connect"></div>

The Kubernetes tab is [Static MCP](/docs/kubernetes/main/documentation/mcp/static-mcp/). The Standalone tab is [Streamable HTTP](/docs/standalone/main/integrations/mcp/servers/http/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="assets/agw-docs/pages/agentgateway/mcp/static.md" section="kubernetes" version="main" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/main/integrations/mcp/servers/http.md" section="standalone" version="main" >}}
{{% /tab %}}
{{< /tabs >}}
