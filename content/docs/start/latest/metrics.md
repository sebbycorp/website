---
title: Metrics
linkTitle: Metrics
description: Read agentgateway metrics on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/metrics/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="Metrics" text="Scrape Prometheus metrics. Kubernetes covers the control plane and the data plane. Standalone covers the data-plane endpoint." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes metrics](/docs/kubernetes/latest/documentation/observability/metrics/overview/). The Standalone tab is the [standalone metrics](/docs/standalone/latest/documentation/observability/metrics/overview/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/documentation/observability/metrics/overview.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/documentation/observability/metrics/overview.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
