---
title: JWT authentication
linkTitle: JWT authentication
description: Verify JWTs on Kubernetes or standalone.
test: skip
aliases:
  - /docs/start/main/jwt/
prev: false
next: false
sidebarHidden: true
---

{{< tutorial-banner title="JWT authentication" text="Check incoming JWTs. The Kubernetes tab is the ext-auth setup. The Standalone tab is the configuration-file policy." cta="Read the guide" anchor="guide" art="logo" >}}

<div id="guide"></div>

The Kubernetes tab is the [Kubernetes JWT setup](/docs/kubernetes/latest/documentation/security/extauth/jwt/setup/). The Standalone tab is the [standalone JWT authentication](/docs/standalone/latest/documentation/configuration/security/authentication/jwt-authn/).

{{< tabs >}}
{{% tab name="Kubernetes" %}}
{{< mode-body file="content/docs/kubernetes/latest/documentation/security/extauth/jwt/setup.md" section="kubernetes" version="latest" >}}
{{% /tab %}}
{{% tab name="Standalone" %}}
{{< mode-body file="content/docs/standalone/latest/documentation/configuration/security/authentication/jwt-authn.md" section="standalone" version="latest" >}}
{{% /tab %}}
{{< /tabs >}}
