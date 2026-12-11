## Try it

Send one request through agentgateway to httpbin. On Linux, run the container on the host network so `127.0.0.1:8000` reaches httpbin. The [non-agentic HTTP quickstart]({{< link-hextra path="/documentation/quickstart/non-agentic-http/" >}}) has the binary steps and the Apple Silicon httpbin flag.

1. Start httpbin.

   ```sh
   docker run --rm -d -p 8000:80 --name httpbin kennethreitz/httpbin@sha256:599fe5e5073102dbb0ee3dbb65f049dab44fa9fc251f6835c9990f8fb196a72b
   ```

2. Create a configuration file with a gateway on port 3000 and a route to httpbin.

   ```yaml
   cat > config.yaml << 'EOF'
   # yaml-language-server: $schema={{< reuse "agw-docs/snippets/schema.md" >}}
   gateways:
     httpbin:
       port: 3000
       protocol: HTTP
   routes:
   - name: httpbin
     gateways: [httpbin]
     backends:
     - host: 127.0.0.1:8000
   EOF
   ```

3. Start agentgateway with that file.

   ```sh
   docker run --rm -d --name agentgateway --network host \
     -v "$PWD/config.yaml:/config.yaml:ro" \
     -e SESSION_KEY="$(openssl rand -hex 32)" \
     {{< reuse "agw-docs/standalone/image-ref.md" >}}:{{< reuse "agw-docs/versions/image-tag.md" >}} \
     -f /config.yaml
   ```

4. Send a request through the gateway.

   ```sh
   curl -i http://localhost:3000/headers
   ```

   Example response:

   ```txt
   HTTP/1.1 200 OK
   content-type: application/json
   ```

Stop the containers when you finish.

```sh
docker stop agentgateway httpbin
```
