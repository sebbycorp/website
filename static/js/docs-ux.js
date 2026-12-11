(function () {
  var NS = "agentgateway-system";
  var AV = "agentgateway.dev/v1alpha1";

  function jwt(entra) {
    if (entra) {
      return [
        "jwtAuth:",
        "  mode: strict",
        "  issuer: https://login.microsoftonline.com/<tenant>/v2.0",
        "  audiences: [\"<api-app-id>\"]",
        "  jwks:",
        "    url: https://login.microsoftonline.com/<tenant>/discovery/v2.0/keys"
      ].join("\n");
    }
    return [
      "jwtAuth:",
      "  mode: strict",
      "  issuer: agentgateway.dev",
      "  audiences: [test.agentgateway.dev]",
      "  jwks:",
      "    file: ./manifests/jwt/pub-key"
    ].join("\n");
  }

  function apiKeyStandalone() {
    return [
      "apiKey:",
      "  mode: strict",
      "  keys:",
      "  - key: sk-testkey-1",
      "    metadata:",
      "      user: test",
      "      role: admin"
    ].join("\n");
  }

  function indent(text, n) {
    var pad = " ".repeat(n);
    return text.split("\n").map(function (line) { return pad + line; }).join("\n");
  }

  function standalone(workload, auth) {
    var policy = "";
    if (auth === "jwt" || auth === "entra") policy = jwt(auth === "entra");
    if (auth === "apikey") policy = apiKeyStandalone();

    if (workload === "llm") {
      var body = ["llm:"];
      if (policy) body.push(indent("policies:\n" + indent(policy, 2), 2));
      body.push(indent([
        "models:",
        "- name: \"openai/*\"",
        "  provider: openAI",
        "  params:",
        "    apiKey: \"$OPENAI_API_KEY\"",
        "  transformation:",
        "    model: llmRequest.model.stripPrefix(\"openai/\")"
      ].join("\n"), 2));
      return body.join("\n");
    }
    if (workload === "mcp") {
      var mcp = ["mcp:", "  port: 3000", "  statefulMode: stateless"];
      if (policy) mcp.push(indent("policies:\n" + indent(policy, 2), 2));
      mcp.push(indent([
        "targets:",
        "- name: mcp",
        "  mcp:",
        "    host: http://localhost:3005/mcp/"
      ].join("\n"), 2));
      return mcp.join("\n");
    }
    var a2a = [
      "config:",
      "  logging:",
      "    format: json",
      "frontendPolicies:",
      "  accessLog:",
      "    add:",
      "      backend: backend",
      "binds:",
      "- port: 3000",
      "  listeners:",
      "  - routes:",
      "    - policies:",
      "        cors:",
      "          allowOrigins:",
      "          - '*'",
      "          allowHeaders:",
      "          - content-type",
      "          - cache-control",
      "        a2a: {}"
    ];
    if (policy) a2a.push(indent(policy, 8));
    a2a.push("      backends:");
    a2a.push("      - host: localhost:9999");
    return a2a.join("\n");
  }

  function k8sPolicy(auth) {
    if (auth === "none") return "";
    var traffic;
    if (auth === "apikey") {
      traffic = [
        "apiKeyAuthentication:",
        "  mode: Strict",
        "  configMapSelector:",
        "    matchLabels:",
        "      app: agentgateway"
      ].join("\n");
    } else if (auth === "entra") {
      traffic = [
        "jwtAuthentication:",
        "  mode: Strict",
        "  providers:",
        "  - issuer: https://login.microsoftonline.com/<tenant>/v2.0",
        "    audiences: [\"<api-app-id>\"]",
        "    jwks:",
        "      remote:",
        "        url: https://login.microsoftonline.com/<tenant>/discovery/v2.0/keys"
      ].join("\n");
    } else {
      traffic = [
        "jwtAuthentication:",
        "  mode: Strict",
        "  providers:",
        "  - issuer: \"${KEYCLOAK_ISSUER}\"",
        "    jwks:",
        "      remote:",
        "        jwksPath: \"${KEYCLOAK_JWKS_PATH}\"",
        "        cacheDuration: \"5m\"",
        "        backendRef:",
        "          group: \"\"",
        "          kind: Service",
        "          name: keycloak",
        "          namespace: keycloak",
        "          port: 8080"
      ].join("\n");
    }
    var docs = [
      "apiVersion: " + AV,
      "kind: AgentgatewayPolicy",
      "metadata:",
      "  name: " + (auth === "apikey" ? "apikey-auth" : "jwt-auth"),
      "  namespace: " + NS,
      "spec:",
      "  targetRefs:",
      "  - group: gateway.networking.k8s.io",
      "    kind: Gateway",
      "    name: agentgateway-proxy",
      "  traffic:",
      indent(traffic, 4)
    ];
    if (auth === "apikey") {
      docs.unshift([
        "apiVersion: v1",
        "kind: ConfigMap",
        "metadata:",
        "  name: apikey",
        "  namespace: " + NS,
        "  labels:",
        "    app: agentgateway",
        "data:",
        "  api-key: |",
        "    {",
        "      \"keyHash\": \"sha256:ec831936fbbab1232344d9da271d1629fabc992aef393d7d54735b210d4ff166\",",
        "      \"metadata\": { \"group\": \"sales\" }",
        "    }",
        "---"
      ].join("\n"));
    }
    return docs.join("\n");
  }

  function kubernetes(workload, auth) {
    var backend, route;
    if (workload === "llm") {
      backend = [
        "apiVersion: " + AV,
        "kind: AgentgatewayBackend",
        "metadata:",
        "  name: openai",
        "  namespace: " + NS,
        "spec:",
        "  ai:",
        "    provider:",
        "      openai: {}",
        "  policies:",
        "    auth:",
        "      secretRef:",
        "        name: openai-secret"
      ].join("\n");
      route = [
        "apiVersion: gateway.networking.k8s.io/v1",
        "kind: HTTPRoute",
        "metadata:",
        "  name: openai",
        "  namespace: " + NS,
        "spec:",
        "  parentRefs:",
        "  - name: agentgateway-proxy",
        "    namespace: " + NS,
        "  rules:",
        "  - backendRefs:",
        "    - name: openai",
        "      namespace: " + NS,
        "      group: agentgateway.dev",
        "      kind: AgentgatewayBackend"
      ].join("\n");
    } else if (workload === "mcp") {
      backend = [
        "apiVersion: " + AV,
        "kind: AgentgatewayBackend",
        "metadata:",
        "  name: mcp-backend",
        "  namespace: " + NS,
        "spec:",
        "  mcp:",
        "    targets:",
        "    - name: mcp-target",
        "      static:",
        "        host: mcp-website-fetcher." + NS + ".svc.cluster.local",
        "        port: 80",
        "        protocol: SSE"
      ].join("\n");
      route = [
        "apiVersion: gateway.networking.k8s.io/v1",
        "kind: HTTPRoute",
        "metadata:",
        "  name: mcp",
        "  namespace: " + NS,
        "spec:",
        "  parentRefs:",
        "  - name: agentgateway-proxy",
        "    namespace: " + NS,
        "  rules:",
        "  - matches:",
        "    - path:",
        "        type: PathPrefix",
        "        value: /mcp",
        "    backendRefs:",
        "    - name: mcp-backend",
        "      group: agentgateway.dev",
        "      kind: AgentgatewayBackend"
      ].join("\n");
    } else {
      backend = [
        "apiVersion: " + AV,
        "kind: AgentgatewayBackend",
        "metadata:",
        "  name: a2a-backend",
        "  namespace: " + NS,
        "spec:",
        "  a2a:",
        "    host: a2a-agent.default.svc.cluster.local",
        "    port: 9090"
      ].join("\n");
      route = [
        "apiVersion: gateway.networking.k8s.io/v1",
        "kind: HTTPRoute",
        "metadata:",
        "  name: a2a",
        "  namespace: " + NS,
        "spec:",
        "  parentRefs:",
        "  - name: agentgateway-proxy",
        "    namespace: " + NS,
        "  rules:",
        "  - matches:",
        "    - path:",
        "        type: PathPrefix",
        "        value: /myagent",
        "    filters:",
        "    - type: URLRewrite",
        "      urlRewrite:",
        "        path:",
        "          type: ReplacePrefixMatch",
        "          replacePrefixMatch: /",
        "    backendRefs:",
        "    - name: a2a-backend",
        "      group: agentgateway.dev",
        "      kind: AgentgatewayBackend"
      ].join("\n");
    }
    var parts = [backend, route];
    var policy = k8sPolicy(auth);
    if (policy) parts.push(policy);
    return parts.join("\n---\n");
  }

  var guides = {
    llm: "docs/start/latest/llm/",
    mcp: "docs/start/latest/mcp/",
    a2a: "docs/start/latest/a2a/",
    jwt: "docs/start/latest/jwt/"
  };

  function renderBuilder() {
    var root = document.getElementById("config-builder");
    if (!root) return;
    var deploy = root.querySelector('[data-build="deploy"]').value;
    var workload = root.querySelector('[data-build="workload"]').value;
    var auth = root.querySelector('[data-build="auth"]').value;
    var yaml = deploy === "kubernetes" ? kubernetes(workload, auth) : standalone(workload, auth);
    document.getElementById("agw-builder-yaml").textContent = yaml;
    var guide = (auth === "jwt" || auth === "entra") ? guides.jwt : guides[workload];
    var link = document.getElementById("agw-builder-guide");
    var logo = document.querySelector(".agw-docs-logo");
    var root = logo ? logo.href : "/";
    link.href = root.replace(/\/$/, "") + "/" + guide;
    link.textContent = auth === "jwt" || auth === "entra" ? "Open the JWT guide" : "Open the guide";
  }

  function copyText(text, button, label) {
    function done() {
      button.textContent = "Copied";
      setTimeout(function () { button.textContent = label; }, 1500);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, done);
    } else done();
  }

  function inline(node) {
    var text = "";
    node.childNodes.forEach(function (child) {
      if (child.nodeType === 3) text += child.textContent;
      else if (child.nodeType === 1) {
        if (child.tagName === "A") text += "[" + child.innerText.trim() + "](" + (child.getAttribute("href") || "") + ")";
        else if (child.tagName === "CODE" && child.parentElement.tagName !== "PRE") text += "`" + child.innerText + "`";
        else if (child.tagName === "STRONG" || child.tagName === "B") text += "**" + child.innerText.trim() + "**";
        else if (child.tagName === "EM" || child.tagName === "I") text += "*" + child.innerText.trim() + "*";
        else text += inline(child);
      }
    });
    return text.replace(/[ \t]+\n/g, "\n").replace(/[ \t]{2,}/g, " ").trim();
  }

  function blocks(root) {
    var lines = [];
    function add(block) {
      if (block && block.trim()) lines.push(block.trim());
    }
    root.querySelectorAll("h1,h2,h3,h4,p,pre,ul,ol").forEach(function (el) {
      if (el.closest("pre") && el.tagName !== "PRE") return;
      if (el.closest('[role="tabpanel"][aria-hidden="true"]')) return;
      if (el.closest(".hextra-tabs-panel") && el.closest(".hextra-tabs-panel").getAttribute("data-state") !== "selected") return;
      var tag = el.tagName;
      if (/^H[1-4]$/.test(tag)) add("#".repeat(Number(tag[1])) + " " + el.innerText.trim());
      else if (tag === "P") add(inline(el));
      else if (tag === "PRE") add("```\n" + el.innerText.replace(/\n$/, "") + "\n```");
      else if (tag === "UL" || tag === "OL") {
        var i = 1;
        var items = [];
        el.querySelectorAll(":scope > li").forEach(function (li) {
          items.push((tag === "OL" ? (i++) + ". " : "- ") + inline(li));
        });
        add(items.join("\n"));
      }
    });
    return lines.join("\n\n");
  }

  function mountCopy() {
    var content = document.querySelector("main .content");
    if (!content || document.querySelector(".agw-copy-page")) return;
    var button = document.createElement("button");
    button.type = "button";
    button.className = "agw-copy-page";
    button.textContent = "Copy Markdown";
    content.insertBefore(button, content.firstChild);
    button.addEventListener("click", function () {
      var title = document.querySelector("main h1");
      var body = blocks(content);
      var md = (title ? "# " + title.innerText.trim() + "\n\n" : "") + body;
      copyText(md.trim(), button, "Copy Markdown");
    });
  }

  function boot() {
    var builder = document.getElementById("config-builder");
    if (builder) {
      builder.addEventListener("change", renderBuilder);
      renderBuilder();
      var copy = document.getElementById("agw-builder-copy");
      copy.addEventListener("click", function () {
        copyText(document.getElementById("agw-builder-yaml").textContent, copy, "Copy");
      });
    }
    mountCopy();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
