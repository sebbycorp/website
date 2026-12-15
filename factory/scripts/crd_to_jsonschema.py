#!/usr/bin/env python3
"""Turn CustomResourceDefinition YAML into strict JSON schemas for kubeconform.

Writes <out>/<group>/<kind lowercase>_<version>.json, matching the kubeconform
schema location  '<out>/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'.
Objects that declare properties and neither additionalProperties nor
x-kubernetes-preserve-unknown-fields reject unknown fields, so a misspelled
field fails instead of passing silently.

  python3 crd_to_jsonschema.py --out schemas crds/*.yaml
"""
import argparse
import json
import sys
from pathlib import Path

import yaml


def fix(node):
    if isinstance(node, dict):
        if node.get("x-kubernetes-int-or-string") or node.get("format") == "int-or-string":
            node.pop("type", None)
            node.pop("format", None)
            node["oneOf"] = [{"type": "string"}, {"type": "integer"}]
        for v in list(node.values()):
            fix(v)
        if (node.get("type") == "object" or "properties" in node) and "properties" in node \
                and "additionalProperties" not in node and not node.get("x-kubernetes-preserve-unknown-fields"):
            node["additionalProperties"] = False
    elif isinstance(node, list):
        for v in node:
            fix(v)
    return node


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    out = Path(a.out)
    n = 0
    for f in a.files:
        for doc in yaml.safe_load_all(open(f)):
            if not isinstance(doc, dict) or doc.get("kind") != "CustomResourceDefinition":
                continue
            spec = doc["spec"]
            group, kind = spec["group"], spec["names"]["kind"].lower()
            for v in spec.get("versions", []):
                schema = (v.get("schema") or {}).get("openAPIV3Schema")
                if not schema:
                    continue
                schema = fix(json.loads(json.dumps(schema)))
                props = schema.setdefault("properties", {})
                props.setdefault("apiVersion", {"type": "string"})
                props.setdefault("kind", {"type": "string"})
                props.setdefault("metadata", {"type": "object"})
                # metadata is validated by the API server, not the CRD schema
                props["metadata"] = {"type": "object"}
                p = out / group / f"{kind}_{v['name']}.json"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(schema))
                n += 1
    print(f"wrote {n} schemas to {out}")
    return 0 if n else 1


if __name__ == "__main__":
    sys.exit(main())
