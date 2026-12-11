---
title: Compress LLM context
weight: 48
description: Shrink large chat requests with an external compressor before they reach the model.
---

> [!NOTE]
> Draft: written and tested by the docs factory, pending review.

A long tool result in `messages` is sent to the model on every later turn. You can send that body to an HTTP compressor first, then replace `messages` with what the compressor returns.

The gateway does this with two policies on the simplified `llm` block. `extAuthz` runs only when the body is at least 16384 bytes and contains `messages`. It POSTs `messages` and `model` to the compressor and stores the returned `messages` on `extauthz.messages`. A request transformation writes those messages back into the body. If the compressor stored nothing, the transformation keeps the original messages.

`failureMode: allow` applies when the compressor cannot be reached. The original messages go to the model, and the client still gets HTTP 200. An HTTP error from the compressor, such as 503, is not that case: the client receives 503 and the gateway log says `reason=ExtAuth`.

The [llm-context-compression example](https://github.com/agentgateway/agentgateway/tree/v1.8.1/examples/llm-context-compression) runs this policy against [Headroom](https://github.com/headroomlabs-ai/headroom). The steps here use a local stand-in that accepts the same JSON and returns `messages`. Headroom itself is not started. Compression can drop details the model needed, and it can change a prefix that the provider had cached. Measure that on your own traffic before you point this policy at a real model.

## Before you begin

- Docker, with `cr.agentgateway.dev/agentgateway:v1.8.1` available to pull.
- Python 3.12 or later.
- On Linux Docker, the `docker run` command below adds `host.docker.internal`. That name is how the container reaches the stand-in on the host.

## Start the stand-in

Save this file as `lab.py`. Port 18787 is `POST /v1/compress`. A tool message whose content is longer than 100 characters is replaced with `compressed-log`. Port 18084 is `POST /v1/chat/completions`. The assistant text is `echo:` plus the messages the gateway forwarded, so you can see whether compression ran. The stand-in does not check an API key.

```python
#!/usr/bin/env python3
"""Mock compressor and OpenAI chat endpoint. No provider key."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, fmt, *args):
        return
    def _json(self, code, payload):
        raw = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n).decode() or "{}")
    def do_POST(self):
        path = self.path.split("?", 1)[0]
        body = self._body()
        if path == "/v1/compress":
            out = []
            for message in body.get("messages") or []:
                content = message.get("content")
                if message.get("role") == "tool" and isinstance(content, str) and len(content) > 100:
                    message = dict(message)
                    message["content"] = "compressed-log"
                out.append(message)
            self._json(200, {"messages": out, "model": body.get("model")})
            return
        if path == "/v1/chat/completions":
            messages = body.get("messages") or []
            self._json(200, {
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "model": body.get("model"),
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": "echo:" + json.dumps(messages)},
                    "finish_reason": "stop",
                }],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            })
            return
        self._json(404, {"error": path})

def serve(port):
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()

if __name__ == "__main__":
    Thread(target=serve, args=(18787,), daemon=True).start()
    print("compressor :18787  llm :18084", flush=True)
    serve(18084)
```

```sh
python3 lab.py > lab.log 2>&1 &
echo $! > lab.pid
for i in 1 2 3 4 5 6; do
  curl -sf -o /dev/null -X POST http://127.0.0.1:18084/v1/chat/completions \
    -H 'content-type: application/json' \
    -d '{"model":"x","messages":[]}' && break
  sleep 0.2
done
```

## Configure the gateway

`apiKey` is the literal `lab-key`. The stand-in ignores it. Do not put a real provider key in this file. `baseUrl` points at the stand-in, so the request does not leave the machine.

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
```

The read-only mount makes agentgateway log that it could not write a session key into `config.yaml`. The listener on port 14011 still starts.

## Verify

Write a small body and a body larger than 16384 bytes:

```sh
python3 - << 'PY'
import json
open("small.json","w").write(json.dumps({
    "model": "lab-model",
    "messages": [{"role": "user", "content": "hi"}],
}))
open("large.json","w").write(json.dumps({
    "model": "lab-model",
    "messages": [
        {"role": "user", "content": "Find the failing requests."},
        {"role": "tool", "tool_call_id": "c1", "content": "x" * 20000},
    ],
}))
print("large", len(open("large.json").read()))
PY
```

`large` prints `20150`.

The small request is under the size condition, so the messages are unchanged. The assistant text contains `"content": "hi"` and does not contain `compressed-log`.

```sh
curl -sS http://127.0.0.1:14011/v1/chat/completions \
  -H 'content-type: application/json' \
  -d @small.json
```

The large request is compressed before it reaches the chat endpoint. The assistant text contains `"content": "compressed-log"` and does not contain the 20000-character `x` string.

```sh
curl -sS http://127.0.0.1:14011/v1/chat/completions \
  -H 'content-type: application/json' \
  -d @large.json
```

Both responses are HTTP 200. The model id in the response is `lab-model`.

## Cleanup

```sh
docker rm -f agw-compress
kill "$(cat lab.pid)"
rm -f small.json large.json
```
