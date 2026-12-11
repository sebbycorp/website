---
title: Compress LLM context
weight: 48
description: Shrink large chat requests with Headroom before they reach the model.
---

A long tool result in `messages` is sent to the model on every later turn. You can send that body to an HTTP compressor first, then replace `messages` with what the compressor returns.

The gateway does this with two policies on the simplified `llm` block. `extAuthz` runs only when the body is at least 16384 bytes and contains `messages`. It POSTs `messages` and `model` to the compressor and stores the returned `messages` on `extauthz.messages`. A request transformation writes those messages back into the body. If the compressor stored nothing, the transformation keeps the original messages.

`failureMode: allow` applies when the compressor cannot be reached. The original messages go to the model, and the client still gets HTTP 200. An HTTP error from the compressor, such as 503, is not that case: the client receives 503 and the gateway log says `reason=ExtAuth`.

This page uses [Headroom](https://github.com/headroomlabs-ai/headroom) `0.27.0-code` as the compressor. Headroom's `POST /v1/compress` accepts `messages` and `model` and returns `messages`. The model in the steps is a local echo, so you can see the compressed messages without a provider key. `apiKey` is the literal `lab-key`. The echo ignores it. Do not put a real provider key in this file.

Compression can drop details the model needed, and it can change a prefix that the provider had cached. The repository example notes a cache-stable Headroom mode for that case: [llm-context-compression](https://github.com/agentgateway/agentgateway/tree/v1.8.1/examples/llm-context-compression). Measure the effect on your own traffic before you point this policy at a real model.

## Before you begin

- Docker, with `cr.agentgateway.dev/agentgateway:v1.8.1` available to pull.
- Python 3.12 or later.
- On Linux Docker, the agentgateway command below adds `host.docker.internal`. That name is how the container reaches Headroom and the echo on the host.

## Start Headroom and the echo

Headroom is pinned to the image that answered `/v1/compress` for the checks below.

```sh
docker run -d --name agw-headroom -p 18787:8787 \
  ghcr.io/chopratejas/headroom:0.27.0-code@sha256:e86f664eca715ca53505f3f2c73a66d82aa56d3d09b39bb2b75f6b131f3e1568 \
  --host 0.0.0.0 --port 8787 --mode cache
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -sf http://127.0.0.1:18787/livez >/dev/null && break
  sleep 0.3
done
```

`GET /livez` returns HTTP 200 when Headroom is up.

Save this file as `lab.py`. It echoes the messages it receives so the check can show what the gateway forwarded.

```python
#!/usr/bin/env python3
"""Echo the chat messages the gateway forwards. No provider key."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, fmt, *args):
        return
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n).decode() or "{}")
        messages = body.get("messages") or []
        raw = json.dumps({
            "id": "chatcmpl-mock",
            "object": "chat.completion",
            "model": body.get("model"),
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "echo:" + json.dumps(messages)},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

if __name__ == "__main__":
    print("llm :18084", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 18084), H).serve_forever()
```

```sh
python3 lab.py > lab.log 2>&1 &
echo $! > lab.pid
for i in 1 2 3 4 5 6; do
  grep -q 'llm :18084' lab.log && break
  sleep 0.2
done
```

## Configure the gateway

Save this file as `config.yaml`:

```yaml
# yaml-language-server: $schema={{< reuse "agw-docs/snippets/schema.md" >}}
llm:
  port: 14011
  policies:
    extAuthz:
      conditional:
      - condition: 'size(request.body) >= 16384 && "messages" in json(request.body)'
        host: host.docker.internal:18787
        protocol:
          http:
            path: '"/v1/compress"'
            body: '{"messages": json(request.body).messages, "model": json(request.body).model}'
            metadata:
              messages: 'json(response.body).messages'
        includeRequestHeaders: ["content-type"]
        failureMode: allow
    transformations:
      conditional:
      - condition: 'size(request.body) >= 16384 && "messages" in json(request.body)'
        request:
          body: 'json(request.body).merge({"messages": default(extauthz.messages, json(request.body).messages)})'
  models:
  - name: "lab-model"
    provider: openAI
    params:
      apiKey: "lab-key"
      baseUrl: "http://host.docker.internal:18084/v1"
```

```sh
docker run -d --name agw-compress \
  --add-host=host.docker.internal:host-gateway \
  -p 14011:14011 \
  -v "$PWD/config.yaml:/config.yaml:ro" \
  cr.agentgateway.dev/agentgateway:v1.8.1 -f /config.yaml
for i in 1 2 3 4 5 6 7 8 9 10; do
  docker logs agw-compress 2>&1 | grep -q 'bind/14011' && break
  sleep 0.2
done
```

The read-only mount makes agentgateway log that it could not write a session key into `config.yaml`. The listener on port 14011 still starts.

## Verify

```sh
python3 - << 'PY'
import json
open("small.json","w").write(json.dumps({
    "model": "lab-model",
    "messages": [{"role": "user", "content": "hi"}],
}))
log = json.dumps([
    {"id": i, "status": "500", "path": "/api/v1/orders", "msg": "timeout waiting for inventory"}
    for i in range(400)
])
open("large.json","w").write(json.dumps({
    "model": "lab-model",
    "messages": [
        {"role": "user", "content": "Find the failing requests."},
        {"role": "tool", "tool_call_id": "c1", "content": log},
    ],
}))
print("large", len(open("large.json").read()), "tool", len(log))
PY
```

`large` prints `44040` and `tool` prints `38290`.

The small request is under the size condition. The assistant text contains `"content": "hi"`.

```sh
curl -sS http://127.0.0.1:14011/v1/chat/completions \
  -H 'content-type: application/json' \
  -d @small.json
```

The large request goes through Headroom. The assistant text still contains `Find the failing requests.` The tool content is Headroom's crushed form, which contains `[400]{id:int,msg:string,path:string,status:string}`, and it no longer contains `"id": 399` from the original JSON.

```sh
curl -sS http://127.0.0.1:14011/v1/chat/completions \
  -H 'content-type: application/json' \
  -d @large.json \
  -o large-out.json
python3 - << 'PY'
import json
text = json.load(open("large-out.json"))["choices"][0]["message"]["content"]
print("user kept", "Find the failing requests." in text)
print("crusher", "[400]{id:int,msg:string,path:string,status:string}" in text)
print("original id 399 gone", '"id": 399' not in text)
PY
```

The check prints `user kept True`, `crusher True`, and `original id 399 gone True`. Both chat responses are HTTP 200. The model id is `lab-model`.

## Cleanup

```sh
docker rm -f agw-compress agw-headroom
kill "$(cat lab.pid)"
rm -f small.json large.json large-out.json
```
