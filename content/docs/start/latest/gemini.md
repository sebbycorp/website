---
title: Gemini
linkTitle: Gemini
description: Configure Gemini for agentgateway on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/gemini/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="Gemini" text="Call Gemini through agentgateway. Kubernetes uses Gateway API resources. Standalone uses a configuration file." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes Gemini provider](/docs/kubernetes/latest/integrations/llm/providers/gemini/). The Standalone tab is the [standalone Gemini provider](/docs/standalone/latest/integrations/llm/providers/gemini/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/integrations/llm/providers/gemini.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/integrations/llm/providers/gemini.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
