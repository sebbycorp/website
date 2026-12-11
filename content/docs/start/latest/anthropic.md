---
title: Anthropic
linkTitle: Anthropic
description: Configure Anthropic Claude for agentgateway on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/anthropic/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="Anthropic" text="Call Claude through agentgateway. Kubernetes uses Gateway API resources. Standalone uses a configuration file." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes Anthropic provider](/docs/kubernetes/latest/integrations/llm/providers/anthropic/). The Standalone tab is the [standalone Anthropic provider](/docs/standalone/latest/integrations/llm/providers/anthropic/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/integrations/llm/providers/anthropic.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/integrations/llm/providers/anthropic.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
