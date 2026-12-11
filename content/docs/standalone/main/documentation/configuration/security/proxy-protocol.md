---
title: PROXY protocol
weight: 70
description: Read the client address from a PROXY protocol header sent by a load balancer.
---

> [!NOTE]
> Draft: written and tested by the docs factory, pending review.

Attaches to: {{< badge content="Frontend" path="/documentation/configuration/overview/">}}

A load balancer that proxies TCP opens the connection from its own address. `frontendPolicies.proxyProtocol` reads a [PROXY protocol](https://www.haproxy.org/download/1.8/doc/proxy-protocol.txt) header on that connection and records the address from the header as the client. Policies and access logs then see that address in `source.address`.

The header has to be the first bytes on the connection. After agentgateway accepts it, the rest of the stream is the normal HTTP or TLS request.

## Before you begin

- Docker, with `cr.agentgateway.dev/agentgateway:v1.8.1` available to pull.
- `nc` (netcat) on the machine where you run the check.

## Turn the header on

`version` is `v1`, `v2`, or `all`. `mode: strict` closes a connection that does not start with a header of the selected version. `mode: optional` accepts a connection either way, and a connection with no header keeps the TCP peer as the client.

An empty `proxyProtocol: {}` means version `v2` and mode `strict`. The steps below set version `v1` so the check can send a text header.

Save this file as `config.yaml`:

```yaml
# yaml-language-server: $schema={{< reuse "agw-docs/snippets/schema.md" >}}
frontendPolicies:
  proxyProtocol:
    version: v1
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

Start agentgateway with that file mounted read-only:

```sh
docker run -d --name agw-proxy-protocol -p 18090:18090 \
  -v "$PWD/config.yaml:/config.yaml:ro" \
  cr.agentgateway.dev/agentgateway:v1.8.1 -f /config.yaml
```

The read-only mount makes agentgateway log that it could not write a session key into `config.yaml`. The listener on port 18090 still starts. `docker logs agw-proxy-protocol` includes `started bind` and `bind/18090`.

## Verify

Send a PROXY v1 header, then an HTTP request. The header names the client as `203.0.113.7` port `12345`.

```sh
printf 'PROXY TCP4 203.0.113.7 192.0.2.1 12345 18090\r\nGET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' \
  | nc -w 2 127.0.0.1 18090
```

The response body is `client=203.0.113.7`. The access log line includes `src.addr=203.0.113.7:12345` and `http.status=200`.

Send the same request with no PROXY header:

```sh
printf 'GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' \
  | nc -w 2 127.0.0.1 18090
```

The command prints nothing. The log contains `proxy protocol error: PROXY protocol header missing`.

A PROXY v2 header sent to this v1 policy is also rejected. The log contains `received PROXY protocol v2 header but policy only allows v1`.

## Cleanup

```sh
docker rm -f agw-proxy-protocol
```
