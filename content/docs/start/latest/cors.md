---
title: CORS
linkTitle: CORS
description: Allow browser calls from another origin on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/cors/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="CORS" text="Tell browsers which origins may call the proxy. Each tab is that deployment's CORS guide." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes CORS](/docs/kubernetes/latest/documentation/security/cors/). The Standalone tab is the [standalone CORS](/docs/standalone/latest/documentation/configuration/security/cors/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/documentation/security/cors.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/documentation/configuration/security/cors.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
