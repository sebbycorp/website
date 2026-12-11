---
title: MCP endpoints
weight: 18
description: Serve more than one MCP path from the simplified mcp configuration.
---

> [!NOTE]
> Draft: written and tested by the docs factory, pending review.

The top-level `targets` list in the simplified `mcp` block is the `/mcp` endpoint. `endpoints` adds more paths, each with its own targets. Clients use Streamable HTTP on the path you set. A path you do not list is not an MCP endpoint.

`endpoints` requires a `gateways` entry. The gateway port is where all of the paths listen.

## Before you begin

- Docker, with `cr.agentgateway.dev/agentgateway:v1.8.1` available to pull.
- Python 3.12 or later, with no extra packages.
- On Linux Docker, the `docker run` command below adds `host.docker.internal`. That name is how the container reaches the mock on the host.

## Start a mock MCP server

Save this file as `lab.py`. It answers `initialize` and `tools/list` on port 18085. It stores no credentials.

```python
#!/usr/bin/env python3
"""One MCP server used by two gateway paths. No credentials."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, fmt, *args):
        return
    def _json(self, code, payload, extra=None):
        raw = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(raw)
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n).decode() or "{}") if n else {}
        if self.path.split("?", 1)[0] != "/mcp":
            self._json(404, {"error": "not found"})
            return
        method = body.get("method")
        rid = body.get("id")
        if method == "initialize":
            self._json(200, {"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "lab", "version": "0"},
            }}, {"mcp-session-id": "lab-session"})
            return
        if method == "tools/list":
            self._json(200, {"jsonrpc": "2.0", "id": rid, "result": {"tools": [
                {"name": "ping", "description": "ping", "inputSchema": {"type": "object"}},
            ]}})
            return
        self._json(202, {})

if __name__ == "__main__":
    print("mcp :18085", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 18085), H).serve_forever()
```

Start it in the background and wait until it prints `mcp :18085`:

```sh
python3 lab.py > lab.log 2>&1 &
echo $! > lab.pid
for i in 1 2 3 4 5 6; do
  grep -q 'mcp :18085' lab.log && break
  sleep 0.2
done
cat lab.log
```

## Configure two paths

Save this file as `config.yaml` in the same directory. `targets` is the `/mcp` path. The `endpoints` entry adds `/sales/mcp`. Both point at the mock.

```yaml
# yaml-language-server: $schema={{< reuse "agw-docs/snippets/schema.md" >}}
gateways:
  default:
    port: 18094
mcp:
  targets:
  - name: shared
    mcp:
      host: http://host.docker.internal:18085/mcp
  endpoints:
  - path: /sales/mcp
    targets:
    - name: sales
      mcp:
        host: http://host.docker.internal:18085/mcp
```

An endpoint inherits policies from the top-level `mcp` block. A policy set on the endpoint replaces the top-level policy of the same type. Authorization rules are the exception: rules from the top level and the endpoint both apply.

Start the gateway:

```sh
docker run -d --name agw-endpoints \
  --add-host=host.docker.internal:host-gateway \
  -p 18094:18094 \
  -v "$PWD/config.yaml:/config.yaml:ro" \
  cr.agentgateway.dev/agentgateway:v1.8.1 -f /config.yaml
```

The read-only mount makes agentgateway log that it could not write a session key into `config.yaml`. The listener on port 18094 still starts.

## Verify

Initialize `/mcp` and `/sales/mcp`. Both return HTTP 200 and a JSON-RPC `initialize` result whose `serverInfo.name` is `lab`.

```sh
curl -sS -D - -o /tmp/mcp-root.txt -w "\n%{http_code}\n" \
  -X POST http://127.0.0.1:18094/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"lab","version":"0"}}}'
```

```sh
curl -sS -D - -o /tmp/mcp-sales.txt -w "\n%{http_code}\n" \
  -X POST http://127.0.0.1:18094/sales/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"lab","version":"0"}}}'
```

Each response includes an `mcp-session-id` header. The two header values are different, because each path has its own target name (`shared` and `sales`).

A path that the configuration does not list returns HTTP 404 and the body `route not found`:

```sh
curl -sS -w "\n%{http_code}\n" \
  -X POST http://127.0.0.1:18094/other \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"lab","version":"0"}}}'
```

## Cleanup

```sh
docker rm -f agw-endpoints
kill "$(cat lab.pid)"
```
