---
title: OpenAI
linkTitle: OpenAI
description: Configure OpenAI for agentgateway on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/llm/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="OpenAI" text="Call OpenAI through agentgateway. Kubernetes uses Gateway API resources. Standalone uses a configuration file." cta="Configure" anchor="configure" art="logo" >}}

<div id="configure"></div>

The Kubernetes tab is the [OpenAI provider](/docs/kubernetes/latest/integrations/llm/providers/openai/) page. The Standalone tab is the [standalone OpenAI](/docs/standalone/latest/integrations/llm/providers/openai/) page.

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="assets/agw-docs/pages/agentgateway/llm/providers/openai.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/integrations/llm/providers/openai.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
