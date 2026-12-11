---
title: SPIFFE Workload API
weight: 12
description: Take the gateway's TLS identity from a local SPIFFE Workload API, such as a SPIRE agent.
---

> [!NOTE]
> Draft: written and tested by the docs factory, pending review.

Attaches to: {{< badge content="Gateway" path="/documentation/configuration/gateways/">}} {{< badge content="Backend" path="/documentation/configuration/backends/">}}

`config.spiffe.endpoint` is the address of a SPIFFE Workload API socket. With that set, a listener can set `tls.spiffe: {}` and present the workload's X.509-SVID instead of a certificate file. A backend can set `backendTLS.spiffe: {}` and verify the upstream's SPIFFE ID with `subjectAltNames`. The SVID rotates while agentgateway is running. The process does not restart for the new certificate.

The listener that uses `tls.spiffe` requires a client certificate. A client that sends none does not finish the handshake. The gateway log says `peer sent no certificates`. The server certificate is still in the handshake, and its URI SAN is the gateway's SPIFFE ID.

The steps below use SPIRE server and agent `1.16.0` on the host network, so the Workload API socket and agentgateway share a network namespace. The gateway container also joins the agent's PID namespace. Without that, SPIRE rejects the connection and logs `could not resolve caller information`. The agent image's default user is uid `65532`, which is the selector on the gateway's registration entry.

This lab uses SPIRE's memory key manager. If the agent container is removed, it cannot attest again with the same token. Generate a new join token and register the entries again.

## Before you begin

- Docker, with these images available:
  - `cr.agentgateway.dev/agentgateway:v1.8.1`
  - `ghcr.io/spiffe/spire-server:1.16.0`
  - `ghcr.io/spiffe/spire-agent:1.16.0`
- Python 3.12 or later, and `openssl`.
- Ports `8081`, `18443`, `18444`, `18096`, `15150`, and `15151` free on the host. The gateway binds the admin UI on `127.0.0.1:15150` so it does not take the default admin port.

## Configure SPIRE

Save the server configuration as `server.conf`:

```hcl
server {
    bind_address = "0.0.0.0"
    bind_port = "8081"
    trust_domain = "example.org"
    data_dir = "/opt/spire/data/server"
    log_level = "INFO"
    ca_key_type = "rsa-2048"
    default_x509_svid_ttl = "1h"
    ca_ttl = "24h"
}

plugins {
    DataStore "sql" {
        plugin_data {
            database_type = "sqlite3"
            connection_string = "/opt/spire/data/server/datastore.sqlite3"
        }
    }
    KeyManager "memory" {
        plugin_data {}
    }
    NodeAttestor "join_token" {
        plugin_data {}
    }
}
```

Save the agent configuration as `agent.conf`. `server_address` is `127.0.0.1` because both containers use the host network.

```hcl
agent {
    data_dir = "/opt/spire/data/agent"
    log_level = "INFO"
    trust_domain = "example.org"
    server_address = "127.0.0.1"
    server_port = "8081"
    socket_path = "/tmp/spire-agent/public/api.sock"
    insecure_bootstrap = true
}

plugins {
    NodeAttestor "join_token" {
        plugin_data {}
    }
    KeyManager "memory" {
        plugin_data {}
    }
    WorkloadAttestor "unix" {
        plugin_data {}
    }
}
```

## Start the server and the agent

```sh
mkdir -p sock
chmod 777 sock
docker run -d --name spire-server --network host \
  -v "$PWD/server.conf:/opt/spire/conf/server/server.conf:ro" \
  ghcr.io/spiffe/spire-server:1.16.0@sha256:ff546f4c62dafc479a0cd79eae9a7b6df2975754d75efd31706098e0d7548837 \
  -config /opt/spire/conf/server/server.conf
for i in 1 2 3 4 5 6 7 8 9 10; do
  docker logs spire-server 2>&1 | grep -q 'Starting Server APIs' && break
  sleep 0.3
done
TOKEN=$(docker exec spire-server /opt/spire/bin/spire-server token generate -spiffeID spiffe://example.org/agent | awk '/Token:/ {print $2}')
docker run -d --name spire-agent --network host \
  -v "$PWD/agent.conf:/opt/spire/conf/agent/agent.conf:ro" \
  -v "$PWD/sock:/tmp/spire-agent/public" \
  ghcr.io/spiffe/spire-agent:1.16.0@sha256:ab3a8ce70435374cc5d84c81eabf0278dc046ddbc0a736d59694ba9e5975b1b6 \
  -config /opt/spire/conf/agent/agent.conf \
  -joinToken "$TOKEN"
for i in 1 2 3 4 5 6 7 8 9 10; do
  docker logs spire-agent 2>&1 | grep -q 'Node attestation was successful' && break
  sleep 0.3
done
```

`docker logs spire-agent` includes `Node attestation was successful`. The socket file is `sock/api.sock`.

## Register the workloads

The agent's SPIFFE ID is the parent of the workload entries. Read it from `agent list`. Register uid `65532` as the gateway and uid `0` as the upstream. `docker exec` into the agent runs as uid `0`, so the fetch below receives the upstream SVID.

```sh
PARENT=$(docker exec spire-server /opt/spire/bin/spire-server agent list | awk -F': ' '/SPIFFE ID/ {print $2; exit}')
docker exec spire-server /opt/spire/bin/spire-server entry create \
  -spiffeID spiffe://example.org/ns/default/sa/gateway \
  -parentID "$PARENT" \
  -selector unix:uid:65532
docker exec spire-server /opt/spire/bin/spire-server entry create \
  -spiffeID spiffe://example.org/ns/default/sa/upstream \
  -parentID "$PARENT" \
  -selector unix:uid:0
sleep 1
mkdir -p sock/svid
docker exec spire-agent /opt/spire/bin/spire-agent api fetch x509 -write /tmp/spire-agent/public/svid
```

The fetch prints `SPIFFE ID: spiffe://example.org/ns/default/sa/upstream`. The key file is mode `600` and owned by root. Copy it out so the upstream process can read it:

```sh
mkdir -p certs
docker cp spire-agent:/tmp/spire-agent/public/svid/svid.0.pem certs/svid.pem
docker cp spire-agent:/tmp/spire-agent/public/svid/svid.0.key certs/svid.key
```

## Start an upstream with that SVID

Save this file as `upstream.py`. It serves HTTPS on port `18444` with the upstream SVID.

```python
#!/usr/bin/env python3
import http.server, ssl
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, fmt, *args):
        return
    def do_GET(self):
        body = b"upstream-ok"
        self.send_response(200)
        self.send_header("content-type", "text/plain")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
httpd = http.server.ThreadingHTTPServer(("0.0.0.0", 18444), H)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("certs/svid.pem", "certs/svid.key")
httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
print("upstream :18444", flush=True)
httpd.serve_forever()
```

```sh
python3 upstream.py > upstream.log 2>&1 &
echo $! > upstream.pid
for i in 1 2 3 4 5 6; do
  grep -q 'upstream :18444' upstream.log && break
  sleep 0.2
done
```

## Configure agentgateway

`tls.spiffe` on the HTTPS gateway makes the listener present the SVID for uid `65532`. `backendTLS.spiffe` on the plain gateway checks that the upstream certificate's URI SAN is `spiffe://example.org/ns/default/sa/upstream`.

Save this file as `config.yaml`:

```yaml
# yaml-language-server: $schema={{< reuse "agw-docs/snippets/schema.md" >}}
config:
  adminAddr: 127.0.0.1:15150
  readinessAddr: 127.0.0.1:15151
  statsAddr: "off"
  spiffe:
    endpoint: unix:///tmp/spire-agent/public/api.sock
gateways:
  https:
    port: 18443
    protocol: HTTPS
    tls:
      spiffe: {}
  plain:
    port: 18096
    protocol: HTTP
routes:
- name: show-client
  gateways: [https]
  policies:
    directResponse:
      status: 200
      bodyExpression: '"id=" + source.spiffeId'
- name: upstream
  gateways: [plain]
  policies:
    backendTLS:
      spiffe: {}
      subjectAltNames:
      - spiffe://example.org/ns/default/sa/upstream
  backends:
  - host: 127.0.0.1:18444
```

`--pid container:spire-agent` puts the gateway in the agent's PID namespace so SPIRE can see the caller. `--network host` is how the socket and the ports are shared.

```sh
docker run -d --name agw-spiffe \
  --pid container:spire-agent \
  --network host \
  -v "$PWD/config.yaml:/config.yaml:ro" \
  -v "$PWD/sock:/tmp/spire-agent/public" \
  cr.agentgateway.dev/agentgateway:v1.8.1 -f /config.yaml
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  docker logs agw-spiffe 2>&1 | grep -q 'bind/18443' && break
  sleep 0.4
done
```

The log includes `connecting to SPIFFE workload API` and `Connected to Workload API`. The read-only mount logs that a session key could not be written into `config.yaml`. The listeners still start.

## Verify

Read the URI SAN on the certificate the HTTPS listener presents:

```sh
echo | openssl s_client -connect 127.0.0.1:18443 -servername localhost 2>/dev/null \
  | openssl x509 -noout -ext subjectAltName
```

The output contains `URI:spiffe://example.org/ns/default/sa/gateway`. `curl` to that port without a client certificate does not get an HTTP status. The gateway log contains `peer sent no certificates`.

Call the upstream through the plain listener:

```sh
curl -sS http://127.0.0.1:18096/
```

The body is `upstream-ok` and the status is HTTP 200. The gateway log contains `endpoint=127.0.0.1:18444` and `http.status=200`.

## Cleanup

`certs/svid.key` is the upstream workload's private key. Delete it with the containers.

```sh
docker rm -f agw-spiffe spire-agent spire-server
kill "$(cat upstream.pid)"
rm -rf sock certs
```
