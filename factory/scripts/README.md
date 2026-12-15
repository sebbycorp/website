# Factory scripts (Phase 1)

Reusable scripts behind the `factory-*` GitHub Actions workflows. The source of truth
is this folder in `sebbycorp/agw-docs-factory`. A vendored copy lives in the website
fork at `factory/scripts/` (the fork can't check out this private repo without a
secret, and the workflows use no secrets).

| File | What it does |
|---|---|
| `golden-paths.yaml` | MVP scope: the golden-path pages, which tab each run picks, the few documented substitutions, and the schema-only page list (incl. JWT/OIDC pages). |
| `docs_blocks.py` | Expands a page's `reuse`/`include`/version shortcodes (via the pinned `solo-io/docs-tests` expander, fork `sebbycorp/docs-tests`) and splits it into code blocks with tab, heading, and example-output context. `--expanded` prints the page as a reader sees it. |
| `run_page.py` | Runs a path's shell steps in page order, one bash per step with env and cwd carried over. A `curl -i` step whose example output shows an HTTP status must return that status. Writes a JSON report and a step-summary table; flags example-output drift (for example `content-length`). |
| `schema_check.py` | Kubernetes manifests -> `kubeconform -strict` (core + Gateway API + agentgateway CRD schemas). Standalone configs -> `schema/config.json`, `agentgateway --validate-only`, and `agentgateway migrate` (deprecations); flags top-level `binds:`. Fragments are counted, not dropped. |
| `crd_to_jsonschema.py` | Converts CRD YAML (Gateway API release bundle, agentgateway-crds chart) to strict JSON schemas for kubeconform. |

## Run locally

```sh
git clone --depth 1 https://github.com/agentgateway/website
git clone https://github.com/sebbycorp/docs-tests && git -C docs-tests checkout cffb38d5d0de6001fb3ce0a72b6af7e65125681b
pip install pyyaml jsonschema

# What would run (no side effects)
python3 scripts/run_page.py --config scripts/golden-paths.yaml --path k8s-quickstart \
  --docs-root website --docs-tests-root docs-tests --dry-run

# Schema check (needs kubeconform, helm, and the agentgateway binary; see factory-schema.yml)
python3 scripts/schema_check.py --config scripts/golden-paths.yaml --docs-root website \
  --docs-tests-root docs-tests --schemas tools/schemas --standalone-schema tools/config.schema.json \
  --agentgateway tools/agentgateway --kubeconform tools/kubeconform
```

## Reading results

- A failed page step is reported with its section, the command, and the reason
  (exit code, or "expected HTTP 200 (from the page's example output), got 404").
  Treat it as a docs bug unless the log shows an infra problem (image pull, runner).
- Substitutions are listed in the step summary, never silent. Phase 1 has two kinds:
  port-forwards and foreground servers run in the background, and the
  `standalone-image` path swaps `agentgateway -f config.yaml` for the official image.
