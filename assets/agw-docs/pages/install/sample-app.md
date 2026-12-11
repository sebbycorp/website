The httpbin app lets you test out agentgateway for non-agentic HTTP traffic by sending requests to it and receiving responses.

## About

Review the following diagram to understand the setup.

```mermaid
flowchart LR
    A[client] -->|example.com| B[gateway proxy]
    B --> C[httpbin backend]
```

* The client calls the `www.example.com` hostname that you set up in the Gateway configuration.
* The agentgateway proxy receives the request. Based on the routing rules that you set up in the Gateway configuration, the gateway proxy forwards the traffic to the backend destination, which is the httpbin service. The gateway proxy is available from an external LoadBalancer service that is backed by an IP address that your cloud provider typically assigns. For testing in a local cluster where you do not have an external service, you can enable port-forwarding so that the gateway proxy listens on the localhost instead.
* The httpbin service receives and responds to the request. Note that the httpbin service does not have to be publicly exposed because the gateway proxy handles the external traffic. Instead, it can have an internal service type, such as ClusterIP.

## Before you begin

{{< reuse "agw-docs/snippets/agentgateway-prereq.md" >}}

## Install httpbin

{{% steps %}}

### Step 1: Install the httpbin app

Install the sample httpbin app.

1. Install the httpbin app.
   ```sh
   kubectl apply -f- <<EOF
   apiVersion: v1
   kind: Namespace
   metadata:
     name: httpbin
   ---
   apiVersion: v1
   kind: ServiceAccount
   metadata:
     name: httpbin
     namespace: httpbin
   ---
   apiVersion: v1
   kind: Service
   metadata:
     name: httpbin
     namespace: httpbin
     labels:
       app: httpbin
       service: httpbin
   spec:
     ports:
       - name: http
         port: 8000
         targetPort: 8080
       - name: tcp
         port: 9000
     selector:
       app: httpbin
   ---
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: httpbin
     namespace: httpbin
   spec:
     replicas: 1
     selector:
       matchLabels:
         app: httpbin
         version: v1
     template:
       metadata:
         labels:
           app: httpbin
           version: v1
       spec:
         serviceAccountName: httpbin
         containers:
           - image: docker.io/mccutchen/go-httpbin@sha256:5104f043c6c828e3bcad6ef30a272a62303a7e7b87ef79b338feb622b89e4785
             imagePullPolicy: IfNotPresent
             name: httpbin
             command: [go-httpbin]
             args:
               - "-port"
               - "8080"
               - "-max-duration"
               - "600s"
             ports:
               - containerPort: 8080
           - name: curl
             image: curlimages/curl:7.83.1
             resources:
               requests:
                 cpu: "100m"
               limits:
                 cpu: "200m"
             imagePullPolicy: IfNotPresent
             command:
               - "tail"
               - "-f"
               - "/dev/null"
   EOF
   ```

   The sample manifest does not set a `securityContext` that meets the `restricted` Pod Security Standard. `kubectl` can warn that the `httpbin` and `curl` containers must set `allowPrivilegeEscalation: false`, drop all capabilities, set `runAsNonRoot: true`, and set `seccompProfile.type` to `RuntimeDefault` or `Localhost`. The pods still run when the namespace warns at `restricted`. A namespace that enforces `restricted` rejects them.

2. Verify that the httpbin app is up and running.

   ```sh
   kubectl get pods -n httpbin
   ```

### Step 2: Create a route to the httpbin app

Create an HTTPRoute resource that routes requests to the httpbin app through the `agentgateway-proxy` Gateway that you created in [Set up an agentgateway proxy]({{< link-hextra path="/documentation/setup/gateway/" >}}).

```sh
kubectl apply -f- <<EOF
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: httpbin
  namespace: httpbin
spec:
  parentRefs:
    - name: agentgateway-proxy
      namespace: {{< reuse "agw-docs/snippets/namespace.md" >}}
  hostnames:
    - "www.example.com"
  rules:
    - backendRefs:
        - name: httpbin
          port: 8000
EOF
```

### Step 3: Send a request to the httpbin app

Send a request to the httpbin app through the agentgateway proxy.

{{< tabs >}}
{{% tab name="Cloud Provider LoadBalancer" %}}
1. Get the external address of the gateway proxy and save it in an environment variable.

   ```sh
   export INGRESS_GW_ADDRESS=$(kubectl get svc -n {{< reuse "agw-docs/snippets/namespace.md" >}} agentgateway-proxy -o=jsonpath="{.status.loadBalancer.ingress[0]['hostname','ip']}")
   echo $INGRESS_GW_ADDRESS
   ```

   If the address is empty or stays `<pending>`, your cluster does not assign external IPs to `LoadBalancer` services. This is the case on bare-metal clusters without a load balancer provider such as MetalLB. Use the **Port-forward for local testing** option instead.

2. Send a request to the httpbin app and verify that you get back a 200 HTTP response code. Note that it might take a few seconds for the load balancer service to become fully ready and accept traffic.

   ```sh
   curl -i http://$INGRESS_GW_ADDRESS:80/headers -H "host: www.example.com"
   ```

   Example output:

   ```txt
   HTTP/1.1 200 OK
   access-control-allow-credentials: true
   access-control-allow-origin: *
   content-type: application/json; encoding=utf-8
   ```
   ```json
   {
     "headers": {
      "Accept": [
        "*/*"
      ],
      "Host": [
        "www.example.com"
      ],
      "User-Agent": [
        "curl/8.7.1"
      ]
    }
   }
   ```
{{% /tab %}}
{{% tab name="Port-forward for local testing" %}}
1. Port-forward the `http` listener of the `agentgateway-proxy` deployment on port 8080.

   ```sh
   kubectl port-forward deployment/agentgateway-proxy -n {{< reuse "agw-docs/snippets/namespace.md" >}} 8080:80
   ```

2. Send a request to the httpbin app and verify that you get back a 200 HTTP response code.

   ```sh
   curl -i localhost:8080/headers -H "host: www.example.com"
   ```

   Example output:

   ```txt
   HTTP/1.1 200 OK
   access-control-allow-credentials: true
   access-control-allow-origin: *
   content-type: application/json; encoding=utf-8
   ```
   
   ```json
   {
     "headers": {
       "Accept": [
         "*/*"
       ],
       "Host": [
         "www.example.com"
       ],
       "User-Agent": [
         "curl/8.7.1"
       ]
     }
   }
   ```
{{% /tab %}}
{{< /tabs >}}

{{% /steps %}}

{{% version exclude-if="1.2.x,1.1.x,1.0.x,2.2.x" %}}
{{< reuse "agw-docs/snippets/verify-admin-ui.md" >}}

{{% conditional-text include-if="kubernetes" %}}
   {{< reuse-image-light src="img/agentgateway-ui-kube-route-http.png" width="600px">}}
   {{< reuse-image-dark srcDark="img/agentgateway-ui-kube-route-http-dark.png" width="600px">}}
{{% /conditional-text %}}
{{% /version %}}

## Next steps

Now that you have {{< reuse "/agw-docs/snippets/kgateway.md" >}} set up and running, check out the following guides to expand your API gateway capabilities.

{{< cards >}}
  {{< card path="/documentation/traffic-management" title="Traffic management" subtitle="Add routing capabilities to your httpbin route." >}}
  {{< card path="/documentation/resiliency" title="Resiliency" subtitle="Make your routes more resilient to failures and disruptions." >}}
  {{< card path="/documentation/security" title="Security" subtitle="Secure routes with external authentication and rate limiting policies." >}}
{{< /cards >}}

## Cleanup

{{< reuse "agw-docs/snippets/cleanup.md" >}}


1. Delete the HTTPRoute.

   ```sh
   kubectl delete httproute httpbin -n httpbin
   ```

2. Delete the httpbin app. This also deletes the `httpbin` namespace.

   ```sh
   kubectl delete namespace httpbin
   ```

3. Delete the Gateway.

   ```sh
   kubectl delete gateway agentgateway-proxy -n {{< reuse "agw-docs/snippets/namespace.md" >}}
   ```
