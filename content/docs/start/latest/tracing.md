---
title: Tracing
linkTitle: Tracing
description: Export traces from agentgateway on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/tracing/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="Tracing" text="Send OTLP traces. Each tab is that deployment's tracing setup." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes tracing setup](/docs/kubernetes/latest/documentation/observability/traces/setup/). The Standalone tab is the [standalone tracing setup](/docs/standalone/latest/documentation/observability/traces/setup/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/documentation/observability/traces/setup.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/documentation/observability/traces/setup.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
