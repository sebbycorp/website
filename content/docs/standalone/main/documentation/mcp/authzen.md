---
title: AuthZEN for MCP tools
weight: 42
description: Ask an OpenID AuthZEN policy decision point before an MCP tools/call is forwarded.
---

> [!NOTE]
> Draft: written and tested by the docs factory, pending review.

[OpenID AuthZEN](https://openid.net/specs/openid-authzen-authorization-api-1_0-ID1.html) is an HTTP API for a policy decision. Agentgateway does not have an AuthZEN policy type. The configuration on this page sends `tools/call` to a decision point with `extAuthz`, then allows the call only when the JSON body says `"decision": true`.

`initialize` and `tools/list` do not carry `mcp.tool`, so the `extAuthz` condition skips them. The decision point is called only for a tool call.

The [mcp-authzen example](https://github.com/agentgateway/agentgateway/tree/v1.8.1/examples/mcp-authzen) in the agentgateway repository uses Keycloak as the issuer and the decision point, and it exchanges the caller's token before calling AuthZEN. That exchange is specific to the example's Keycloak client. The steps here use a local signing key and a local decision point so the same gateway rules can run without an identity-provider account.

## Before you begin

- Docker, with `cr.agentgateway.dev/agentgateway:v1.8.1` available to pull.
- Python 3.12 or later, and `openssl`.
- On Linux Docker, the `docker run` command below adds `host.docker.internal`. That name is how the container reaches the processes on the host.

## Start the local issuer, decision point, and MCP server

Save the following program as `lab.py`. It writes `key.pem`, `jwks.json`, and `token.txt` in the current directory, then listens on three ports:

- `18081` serves the JWKS at `/jwks` and is the token `iss`.
- `18082` is the AuthZEN decision point. `POST /access/v1/evaluation` returns `{"decision": false}` for the tool `approve_payment` and `{"decision": true}` for every other tool. The HTTP status is 200 in both cases.
- `18083` is an MCP server with tools `list_accounts` and `approve_payment`.

The token in `token.txt` is signed by `key.pem`. It is not a credential for a real issuer. `sub` is `alice` and `azp` is `demo-cli`.

```python
#!/usr/bin/env python3
"""Local JWKS, AuthZEN PDP, and MCP server for the AuthZEN lab. No real credentials."""
import base64, json, os, subprocess, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = os.path.join(HERE, "key.pem")
TOKEN_PATH = os.path.join(HERE, "token.txt")
ISSUER = "http://127.0.0.1:18081"

def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

def ensure_token():
    if not os.path.exists(KEY):
        subprocess.check_call(["openssl", "genrsa", "-out", KEY, "2048"], stderr=subprocess.DEVNULL)
    mod = subprocess.check_output(["openssl", "rsa", "-in", KEY, "-modulus", "-noout"], text=True)
    n = b64(bytes.fromhex(mod.strip().split("=", 1)[1]))
    jwks = {"keys": [{"kty": "RSA", "kid": "lab", "use": "sig", "alg": "RS256", "n": n, "e": "AQAB"}]}
    open(os.path.join(HERE, "jwks.json"), "w").write(json.dumps(jwks))
    now = int(time.time())
    header = b64(json.dumps({"alg": "RS256", "typ": "JWT", "kid": "lab"}).encode())
    payload = b64(json.dumps({
        "iss": ISSUER, "aud": "mcp", "sub": "alice", "azp": "demo-cli",
        "iat": now, "exp": now + 3600,
    }).encode())
    signing = os.path.join(HERE, "signing.bin")
    open(signing, "wb").write(f"{header}.{payload}".encode())
    sig = os.path.join(HERE, "sig.bin")
    subprocess.check_call(["openssl", "dgst", "-sha256", "-sign", KEY, "-out", sig, signing])
    token = f"{header}.{payload}.{b64(open(sig, 'rb').read())}"
    open(TOKEN_PATH, "w").write(token)
    print(f"token written to {TOKEN_PATH}", flush=True)

JWKS = None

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
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return {}
        return json.loads(self.rfile.read(n).decode() or "{}")
    def do_GET(self):
        if self.path.split("?", 1)[0] == "/jwks":
            self._json(200, JWKS)
            return
        self._json(404, {"error": "not found"})
    def do_POST(self):
        path = self.path.split("?", 1)[0]
        body = self._body()
        if path == "/access/v1/evaluation":
            tool = (body.get("resource") or {}).get("id")
            self._json(200, {"decision": tool != "approve_payment"})
            return
        if path != "/mcp":
            self._json(404, {"error": path})
            return
        method = body.get("method")
        rid = body.get("id")
        if method == "initialize":
            self._json(200, {"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "payments", "version": "0"},
            }}, {"mcp-session-id": "lab-session"})
            return
        if method == "notifications/initialized":
            self._json(202, {})
            return
        if method == "tools/list":
            self._json(200, {"jsonrpc": "2.0", "id": rid, "result": {"tools": [
                {"name": "list_accounts", "description": "List accounts", "inputSchema": {"type": "object"}},
                {"name": "approve_payment", "description": "Approve a payment", "inputSchema": {"type": "object"}},
            ]}})
            return
        if method == "tools/call":
            name = (body.get("params") or {}).get("name")
            self._json(200, {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": f"ran {name}"}],
            }})
            return
        self._json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "method not found"}})

def serve(port):
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()

if __name__ == "__main__":
    ensure_token()
    JWKS = json.load(open(os.path.join(HERE, "jwks.json")))
    for port in (18082, 18083):
        Thread(target=serve, args=(port,), daemon=True).start()
    print("jwks :18081  pdp :18082  mcp :18083", flush=True)
    serve(18081)
```

Start it, and wait until the JWKS URL answers, before starting the gateway. If the gateway starts first, it exits with `failed to load JWKS`.

```sh
python3 lab.py > lab.log 2>&1 &
echo $! > lab.pid
for i in 1 2 3 4 5 6 7 8; do
  curl -sf http://127.0.0.1:18081/jwks >/dev/null && break
  sleep 0.2
done
```

## Configure the gateway

`jwtAuth.mode` is `strict`. The default mode is `optional`, and in that mode `initialize` succeeds with no token. `strict` returns HTTP 401 and the body `authentication failed` when the token is missing or does not verify.

The `extAuthz` body is the AuthZEN evaluation request: `subject.id` is `jwt.sub`, `resource.id` is the tool name, and `action.name` is `tools/call`. The decision point's `decision` field is stored as `extauthz.decision`. The authorization rule requires that value to be true when the request is a tool call.

Save this file as `config.yaml`:

```yaml
# yaml-language-server: $schema={{< reuse "agw-docs/snippets/schema.md" >}}
mcp:
  port: 18092
  policies:
    jwtAuth:
      mode: strict
      issuer: http://127.0.0.1:18081
      audiences: [mcp]
      jwks:
        url: http://host.docker.internal:18081/jwks
    extAuthz:
      conditional:
      - condition: has(mcp.tool)
        host: host.docker.internal:18082
        protocol:
          http:
            path: '"/access/v1/evaluation"'
            addRequestHeaders:
              content-type: '"application/json"'
              :method: '"POST"'
            body: |
              {
                "subject": {"type": "user", "id": jwt.sub},
                "resource": {"type": "tool", "id": mcp.tool.name},
                "action": {"name": "tools/call"},
                "context": {"agent": jwt.azp}
              }
            metadata:
              decision: json(response.body).decision
    authorization:
      rules:
      - require: '!has(mcp.tool) || extauthz.decision == true'
  targets:
  - name: payments
    mcp:
      host: http://host.docker.internal:18083/mcp
```

```sh
docker run -d --name agw-authzen \
  --add-host=host.docker.internal:host-gateway \
  -p 18092:18092 \
  -v "$PWD/config.yaml:/config.yaml:ro" \
  cr.agentgateway.dev/agentgateway:v1.8.1 -f /config.yaml
```

The read-only mount makes agentgateway log that it could not write a session key into `config.yaml`. The listener on port 18092 still starts. MCP sessions still work. The log says the session ids are not encrypted.

## Verify

```sh
TOKEN=$(cat token.txt)
```

A call with no token is rejected:

```sh
curl -sS -w "\n%{http_code}\n" -X POST http://127.0.0.1:18092/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"lab","version":"0"}}}'
```

The body is `authentication failed` and the status is 401.

Initialize with the token and save the session id:

```sh
curl -sS -D /tmp/init.hdr -o /tmp/init.body -w "%{http_code}\n" \
  -X POST http://127.0.0.1:18092/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -H "authorization: Bearer $TOKEN" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"lab","version":"0"}}}'
SID=$(awk 'tolower($1)=="mcp-session-id:" {print $2}' /tmp/init.hdr | tr -d '\r')
```

The status is 200. List tools with that session:

```sh
curl -sS -w "\n%{http_code}\n" -X POST http://127.0.0.1:18092/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -H "authorization: Bearer $TOKEN" \
  -H "mcp-session-id: $SID" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
```

The status is 200 and the result lists `list_accounts` and `approve_payment`.

Call `list_accounts`. The decision point returns `"decision": true`, and the tool runs:

```sh
curl -sS -w "\n%{http_code}\n" -X POST http://127.0.0.1:18092/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -H "authorization: Bearer $TOKEN" \
  -H "mcp-session-id: $SID" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_accounts","arguments":{}}}'
```

The status is 200 and the tool text is `ran list_accounts`.

Call `approve_payment`. The decision point returns `"decision": false`. The gateway answers before the tool runs:

```sh
curl -sS -w "\n%{http_code}\n" -X POST http://127.0.0.1:18092/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -H "authorization: Bearer $TOKEN" \
  -H "mcp-session-id: $SID" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"approve_payment","arguments":{}}}'
```

The body is `authorization failed` and the status is 403. The gateway log contains `reason=Authorization`.

## Cleanup

```sh
docker rm -f agw-authzen
kill "$(cat lab.pid)"
rm -f key.pem jwks.json token.txt signing.bin sig.bin
```

`key.pem` is a private key for this local issuer. Delete it with the other files. Do not commit it.
