---
title: Rate limiting
linkTitle: Rate limiting
description: Limit requests on Kubernetes or standalone.
test: skip
prev: false
next: false
---

{{< tutorial-banner title="Rate limiting" text="Cap how fast clients can call through the proxy. Kubernetes applies a local limit with a policy. Standalone sets the limit in the configuration file." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes local rate limiting](/docs/kubernetes/main/documentation/security/rate-limit/local/). The Standalone tab is the [standalone rate limiting](/docs/standalone/main/documentation/configuration/resiliency/rate-limits/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/main/documentation/security/rate-limit/local.md" section="kubernetes" version="main" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/main/documentation/configuration/resiliency/rate-limits.md" section="standalone" version="main" >}}
{{% /tab %}}
{{< /tabs >}}
