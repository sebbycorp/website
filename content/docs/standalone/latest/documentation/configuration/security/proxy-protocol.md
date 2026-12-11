---
title: PROXY protocol
weight: 70
description: Read the client address from a PROXY protocol header sent by a load balancer.
---

Attaches to: {{< badge content="Frontend" path="/documentation/configuration/overview/">}}

A load balancer that proxies TCP opens the connection from its own address. `frontendPolicies.proxyProtocol` reads a [PROXY protocol](https://www.haproxy.org/download/1.8/doc/proxy-protocol.txt) header on that connection and records the address from the header as the client. Policies and access logs then see that address in `source.address`.

The header has to be the first bytes on the connection. After agentgateway accepts it, the rest of the stream is the normal HTTP or TLS request.

`version` is `v2` (the default), `v1`, or `all`. `mode: strict` (the default) closes a connection that does not start with a header of the selected version. `mode: optional` accepts a connection either way, and a connection with no header keeps the TCP peer as the client.

## Before you begin

- Docker, with `cr.agentgateway.dev/agentgateway:v1.8.1` available to pull.
- Python 3.12 or later. The v1 check also uses `nc`.

## Accept PROXY v2

Save this file as `config.yaml`. Version `v2` is the binary header that most load balancers send.

```yaml
# yaml-language-server: $schema={{< reuse "agw-docs/snippets/schema.md" >}}
frontendPolicies:
  proxyProtocol:
    version: v2
    mode: strict
gateways:
  default:
    port: 18090
    protocol: HTTP
routes:
- policies:
    directResponse:
      status: 200
      bodyExpression: '"client=" + source.address'
```

Start agentgateway with that file mounted read-only, and wait until the log contains `bind/18090`:

```sh
docker run -d --name agw-proxy-protocol -p 18090:18090 \
  -v "$PWD/config.yaml:/config.yaml:ro" \
  cr.agentgateway.dev/agentgateway:v1.8.1 -f /config.yaml
for i in 1 2 3 4 5 6 7 8 9 10; do
  docker logs agw-proxy-protocol 2>&1 | grep -q 'bind/18090' && break
  sleep 0.2
done
```

The read-only mount makes agentgateway log that it could not write a session key into `config.yaml`. The listener still starts.

## Verify v2

This sends a PROXY v2 header for client `198.51.100.8` port `4444`, then an HTTP request.

```sh
python3 - << 'PY'
import socket, struct
port = 18090
http = b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
sig = b"\r\n\r\n\x00\r\nQUIT\n"
addr = socket.inet_aton("198.51.100.8") + socket.inet_aton("192.0.2.1") + struct.pack("!HH", 4444, port)
hdr = sig + bytes([0x21, 0x11]) + struct.pack("!H", len(addr)) + addr
s = socket.create_connection(("127.0.0.1", port), 3)
s.sendall(hdr + http)
s.shutdown(socket.SHUT_WR)
s.settimeout(2)
data = b""
try:
    while True:
        chunk = s.recv(4096)
        if not chunk:
            break
        data += chunk
except socket.timeout:
    pass
print(data.decode() or "<empty>")
PY
```

The response body is `client=198.51.100.8`. The access log includes `src.addr=198.51.100.8:4444` and `http.status=200`.

A request with no header prints nothing. The log contains `proxy protocol error: PROXY protocol header missing`.

```sh
python3 - << 'PY'
import socket
http = b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
s = socket.create_connection(("127.0.0.1", 18090), 3)
s.sendall(http)
s.shutdown(socket.SHUT_WR)
s.settimeout(2)
data = b""
try:
    while True:
        chunk = s.recv(4096)
        if not chunk:
            break
        data += chunk
except socket.timeout:
    pass
print(data.decode() or "<empty>")
PY
```

## PROXY v1

Set `version: v1` when the load balancer sends the text header. Replace the `proxyProtocol` block and leave the rest of the file as it is:

```yaml
proxyProtocol:
  version: v1
  mode: strict
```

Agentgateway reloads the file. A v1 header for `203.0.113.7` port `12345` returns `client=203.0.113.7`:

```sh
printf 'PROXY TCP4 203.0.113.7 192.0.2.1 12345 18090\r\nGET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' \
  | nc -w 2 127.0.0.1 18090
```

A PROXY v2 header sent to this v1 policy is rejected. The log contains `received PROXY protocol v2 header but policy only allows v1`.

## Cleanup

```sh
docker rm -f agw-proxy-protocol
```
