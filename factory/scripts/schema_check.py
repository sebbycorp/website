#!/usr/bin/env python3
"""Validate the config in golden-path docs pages.

Kubernetes pages: every manifest (YAML fences and kubectl heredocs) with apiVersion
and kind goes through kubeconform -strict, with the core Kubernetes schemas plus
the CRD schemas made by crd_to_jsonschema.py (Gateway API + agentgateway CRDs).

Standalone pages: every YAML fence or heredoc whose top-level keys are all
agentgateway config sections is validated three ways: the published JSON schema
(schema/config.json at the release tag), `agentgateway --validate-only`, and
`agentgateway migrate` on a copy (any rewrite means deprecated fields). Top-level
`binds:` is flagged as the legacy low-level API.

Fragments (snippets without apiVersion/kind, or partial standalone config) are
listed as skipped, never silently dropped.

Exit 1 when any manifest or config is invalid. Deprecations are warnings.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_blocks  # noqa: E402

HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n(.*?)\n\s*\2\s*$", re.S | re.M)
GH = os.environ.get("GITHUB_ACTIONS") == "true"
# A standalone snippet is a whole config only if it has one of these sections.
# Others alone (policies:, services:, backends:) are route-level fragments or
# unrelated YAML such as a Docker Compose file.
ANCHOR_KEYS = {"gateways", "binds", "routes", "tcpRoutes", "llm", "mcp", "config", "ui", "frontendPolicies"}
# --validate-only also loads JWKS files/URLs and secrets. Failing on those means the
# page needs its environment, not that the config is wrong.
RUNTIME_ERR_RE = re.compile(r"failed to load JWKS|read resource file|upstream call failed|is required when|oidc discovery|"
                            r"environment variable not found|No such file or directory|Connection refused", re.I)
EXPORT_RE = re.compile(r"^\s*export\s+([A-Z_][A-Z0-9_]*)=(.*)$", re.M)
ENV_REF_RE = re.compile(r"\$\{?([A-Z_][A-Z0-9_]*)\}?")


def gh(level, title, msg):
    if GH:
        msg = msg.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::{level} title={title}::{msg}")


def snippets(block):
    """(text, origin, quoted) for each YAML payload in a block."""
    if block.kind == "config" and block.lang in ("yaml", "yml"):
        yield block.code, "yaml fence", True
    elif block.kind == "command":
        for m in HEREDOC_RE.finditer(block.code):
            yield m.group(3), "heredoc", bool(m.group(1))


def load_docs(text):
    try:
        return [d for d in yaml.safe_load_all(text) if d is not None], None
    except yaml.YAMLError as e:
        return None, str(e).split("\n")[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--docs-root", default=".")
    ap.add_argument("--docs-tests-root", default=os.environ.get("DOCS_TESTS_ROOT", "docs-tests"))
    ap.add_argument("--schemas", required=True, help="dir from crd_to_jsonschema.py")
    ap.add_argument("--standalone-schema", required=True, help="agentgateway schema/config.json")
    ap.add_argument("--agentgateway", default="agentgateway", help="agentgateway binary for --validate-only/migrate")
    ap.add_argument("--kubeconform", default="kubeconform")
    ap.add_argument("--kube-version", default="1.33.0")
    ap.add_argument("--report", default="schema-report.json")
    a = ap.parse_args()

    import jsonschema
    if Path(a.agentgateway).exists():
        a.agentgateway = str(Path(a.agentgateway).resolve())
    cfg = yaml.safe_load(open(a.config))
    std_schema = json.load(open(a.standalone_schema))
    std_keys = set(std_schema["properties"])
    validator = jsonschema.Draft202012Validator(std_schema)
    tmp = Path(tempfile.mkdtemp(prefix="factory-schema-"))
    rows, errors, warnings = [], 0, 0

    for mode, pages in cfg["schema_pages"].items():
        for page in pages:
            blocks, _ = docs_blocks.load(a.docs_root, page, a.docs_tests_root, cfg.get("version", "latest"))
            # Variables the page tells the reader to export (no command substitution),
            # so ${ENTRA_ISSUER}-style references validate with realistic shapes.
            page_env = {}
            for b in blocks:
                if b.kind != "command":
                    continue
                for m in EXPORT_RE.finditer(b.code):
                    name, val = m.group(1), m.group(2).strip().strip('"').strip("'")
                    if "$(" in val or "`" in val:
                        continue
                    page_env[name] = ENV_REF_RE.sub(lambda r: page_env.get(r.group(1), "factory-placeholder"), val)
            for b in blocks:
                for text, origin, quoted in snippets(b):
                    base = {"page": page, "line": b.line, "block": b.index, "origin": origin,
                            "section": " > ".join(b.headings), "tabs": [t["name"] for t in b.tabs]}
                    docs, perr = load_docs(text)
                    if perr:
                        # A heredoc that is not YAML (a script, JSON payload) is not config.
                        if origin == "yaml fence":
                            rows.append({**base, "kind": "?", "result": "invalid", "detail": f"YAML does not parse: {perr}"})
                            errors += 1
                            gh("error", f"Unparseable YAML: {page}", f"{base['section']}: {perr}")
                        continue
                    for i, d in enumerate(docs):
                        if not isinstance(d, dict):
                            continue
                        if mode == "kubernetes":
                            if "apiVersion" not in d or "kind" not in d:
                                rows.append({**base, "kind": "fragment", "result": "skipped", "detail": "no apiVersion/kind"})
                                continue
                            f = tmp / f"k-{len(rows):04d}.yaml"
                            f.write_text(yaml.safe_dump(d, sort_keys=False))
                            p = subprocess.run([a.kubeconform, "-strict", "-summary=false", "-output", "json",
                                                "-kubernetes-version", a.kube_version,
                                                "-schema-location", "default",
                                                "-schema-location", f"{a.schemas}/{{{{.Group}}}}/{{{{.ResourceKind}}}}_{{{{.ResourceAPIVersion}}}}.json",
                                                str(f)], capture_output=True, text=True)
                            res = json.loads(p.stdout or "{}").get("resources", [])
                            status = res[0]["status"] if res else ("statusValid" if p.returncode == 0 else "statusError")
                            msg = res[0].get("msg", "") if res else p.stderr.strip()
                            kind = f"{d.get('apiVersion')}/{d.get('kind')} {((d.get('metadata') or {}).get('name') or '')}"
                            if status == "statusValid":
                                rows.append({**base, "kind": kind, "result": "valid", "detail": ""})
                            elif status == "statusSkipped":
                                rows.append({**base, "kind": kind, "result": "skipped", "detail": "no schema"})
                            else:
                                if "could not find schema" in msg:
                                    rows.append({**base, "kind": kind, "result": "no-schema", "detail": msg})
                                    warnings += 1
                                    gh("warning", f"No schema for {kind}", f"{page} ({base['section']})")
                                    continue
                                rows.append({**base, "kind": kind, "result": "invalid", "detail": msg})
                                errors += 1
                                gh("error", f"Invalid manifest in {page}", f"{kind} ({base['section']}): {msg}")
                        else:
                            keys = set(d)
                            if not keys & ANCHOR_KEYS:
                                rows.append({**base, "kind": "fragment", "result": "skipped",
                                             "detail": f"top-level keys {sorted(keys)[:4]} are not a whole config"})
                                continue
                            if not keys <= std_keys:
                                rows.append({**base, "kind": "fragment", "result": "skipped",
                                             "detail": f"top-level keys {sorted(keys - std_keys)[:4]} are not config sections"})
                                continue
                            notes, bad = [], []
                            for e in sorted(validator.iter_errors(d), key=lambda e: list(e.path))[:5]:
                                bad.append(f"schema: {'/'.join(map(str, e.path)) or '(root)'}: {e.message[:200]}")
                            f = tmp / f"s-{len(rows):04d}.yaml"
                            f.write_text(text if len(docs) == 1 else yaml.safe_dump(d, sort_keys=False))
                            if shutil.which(a.agentgateway) or Path(a.agentgateway).exists():
                                # Give every $VAR the page references a placeholder, as a reader would export it.
                                env = dict(os.environ)
                                env.update(page_env)
                                for v in set(ENV_REF_RE.findall(text)):
                                    env.setdefault(v, "https://factory-placeholder.example.com")
                                # Session cookie key: 32 random bytes as hex, like `openssl rand -hex 32` on the page.
                                env.setdefault("OIDC_COOKIE_SECRET", "0123456789abcdef" * 4)
                                p = subprocess.run([a.agentgateway, "--validate-only", "-f", str(f)],
                                                   capture_output=True, text=True, timeout=30, env=env, cwd=tmp)
                                if p.returncode != 0:
                                    err = " ".join((p.stderr or p.stdout).strip().split())[-300:]
                                    if RUNTIME_ERR_RE.search(err):
                                        notes.append("--validate-only needs the page's environment (not checked): " + err[:160])
                                    else:
                                        bad.append("agentgateway --validate-only: " + err)
                                mig = tmp / f"m-{len(rows):04d}.yaml"
                                shutil.copy(f, mig)
                                subprocess.run([a.agentgateway, "migrate", "-f", str(mig)], capture_output=True, timeout=30)
                                if yaml.safe_load(mig.read_text()) != d:
                                    notes.append("`agentgateway migrate` rewrites this config (deprecated fields)")
                            if "binds" in d:
                                notes.append("uses top-level `binds:` (legacy low-level API; prefer gateways/routes)")
                            kind = "standalone config [" + ", ".join(sorted(keys)) + "]"
                            if bad:
                                rows.append({**base, "kind": kind, "result": "invalid", "detail": "; ".join(bad), "notes": notes})
                                errors += 1
                                gh("error", f"Invalid standalone config in {page}", f"{base['section']}: {'; '.join(bad)}")
                            else:
                                dep = [n for n in notes if "validate-only needs" not in n]
                                rows.append({**base, "kind": kind,
                                             "result": "deprecated" if dep else ("valid (schema only)" if notes else "valid"),
                                             "detail": "; ".join(notes)})
                            notes = [n for n in notes if "validate-only needs" not in n]
                            if notes:
                                warnings += 1
                                gh("warning", f"Deprecated config in {page}", f"{base['section']}: {'; '.join(notes)}")

    Path(a.report).write_text(json.dumps({"errors": errors, "warnings": warnings, "rows": rows}, indent=2))
    counts = {}
    for r in rows:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    lines = ["### Schema check", "", f"Results: {json.dumps(counts)}", "",
             "| Page | Section | Object | Result | Detail |", "|---|---|---|---|---|"]
    for r in rows:
        if r["result"] == "skipped" and r["kind"] == "fragment":
            continue
        lines.append(f"| `{r['page'].split('/latest/')[-1]}` | {r['section']} | {r['kind']} | {r['result']} | {r['detail'][:300].replace('|', '/')} |")
    frag = [r for r in rows if r["kind"] == "fragment"]
    lines += ["", f"{len(frag)} fragment(s) skipped (no apiVersion/kind, or partial standalone config)."]
    text = "\n".join(lines) + "\n"
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as fh:
            fh.write(text)
    print(text)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
