#!/usr/bin/env python3
"""Run the shell steps of one or more docs pages in order, like a reader would.

Steps come from docs_blocks.py (reuse shortcodes expanded). One tab per tabs group
is chosen with the path's prefer_tabs rules from golden-paths.yaml. Every step runs
in its own bash with `set -eo pipefail`; exported variables and the working
directory carry over to the next step. When the page shows an example output with
an HTTP status line after a curl -i, the step must return that status (retried a
few times, because a route takes a moment to program).

  python3 run_page.py --config golden-paths.yaml --path k8s-quickstart \
      --docs-root website --docs-tests-root docs-tests --workdir /tmp/run

Exit code 0 = every selected step passed, 1 = a page step failed (docs or infra;
see the report), 2 = usage/script error.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_blocks  # noqa: E402

HTTP_STATUS_RE = re.compile(r"HTTP/[0-9.]+ ([0-9]{3})")
# Read-only checks a reader simply runs again while things come up.
READONLY_RE = re.compile(r"^\s*(kubectl (get|describe|logs|wait)|curl|docker (ps|logs)|helm (list|status)|echo)\b")
GH = os.environ.get("GITHUB_ACTIONS") == "true"


def merged(defaults, page_cfg, key, default):
    if key in page_cfg:
        return page_cfg[key]
    return defaults.get(key, default)


def choose_tabs(groups, prefer):
    chosen = {}
    for gid, names in groups.items():
        pick = None
        for p in prefer:
            if p in names:
                pick = p
                break
        chosen[int(gid)] = pick if pick is not None else (names[0] if names else None)
    return chosen


def in_chosen_tabs(block, chosen):
    return all(chosen.get(int(t["group"])) == t["name"] for t in block["tabs"])


def under(block, sections):
    return any(h in sections for h in block["headings"])


def transform(code, background, replace, step_id, logdir):
    notes = []
    out = []
    for line in code.split("\n"):
        new = line
        for r in replace:
            if re.search(r["pattern"], new):
                new = r["with"]
                notes.append(f"replaced `{line.strip()}` with `{new}`")
        for pat in background:
            if re.search(pat, new):
                # A reader re-runs a port-forward that dropped because the pod was not
                # ready yet; the loop does the same (it keeps restarting the command).
                log = f"{logdir}/bg-{step_id}.log"
                cmdf = f"{logdir}/bg-{step_id}.sh"
                Path(cmdf).write_text(new.strip() + "\n")
                if re.search(r"\bport-forward\b", new):
                    new = (f"nohup bash -c 'for i in $(seq 1 120); do bash \"$0\"; sleep 2; done' {cmdf} "
                           f"> {log} 2>&1 < /dev/null &\nsleep 5")
                    notes.append(f"ran `{line.strip()}` in the background, restarted if it exits (log: {log})")
                else:
                    new = f"nohup bash {cmdf} > {log} 2>&1 < /dev/null &\nsleep 5"
                    notes.append(f"ran `{line.strip()}` in the background (log: {log})")
                break
        out.append(new)
    return "\n".join(out), notes


def gh_escape(s):
    return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def run_step(script, workdir, envf, cwdf, outf, timeout):
    # Paths go in as positional args ($1-$3): sourcing the saved env must not be able
    # to overwrite them. Only the page's own variables are carried to the next step.
    wrapper = (
        'set -eo pipefail; source "$2"; cd "$(cat "$3")"; source "$1"; '
        'export -p | grep -vE "^declare -x (PWD|OLDPWD|SHLVL|_)=" > "$2.next"; pwd > "$3.next"'
    )
    with open(outf, "w") as fh:
        try:
            p = subprocess.run(["bash", "-c", wrapper, "factory-step", str(script), str(envf), str(cwdf)],
                               stdout=fh, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            fh.write(f"\n[factory] step timed out after {timeout}s\n")
            rc = 124
    if rc == 0:
        os.replace(f"{envf}.next", envf)
        os.replace(f"{cwdf}.next", cwdf)
    return rc, Path(outf).read_text(errors="replace")


def header_drift(expected, actual):
    notes = []
    for hdr in ("content-length", "content-type"):
        e = re.search(rf"^{hdr}:\s*(.+)$", expected or "", re.I | re.M)
        a = re.search(rf"^{hdr}:\s*(.+)$", actual or "", re.I | re.M)
        if e and a and e.group(1).strip() != a.group(1).strip():
            notes.append(f"example output shows `{hdr}: {e.group(1).strip()}` but the run returned `{a.group(1).strip()}`")
    return notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--path", required=True, help="key under paths: in the config")
    ap.add_argument("--docs-root", default=".")
    ap.add_argument("--docs-tests-root", default=os.environ.get("DOCS_TESTS_ROOT", "docs-tests"))
    ap.add_argument("--workdir", default="/tmp/factory-run")
    ap.add_argument("--phase", choices=["main", "cleanup"], default="main")
    ap.add_argument("--report", default=None)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--retries", type=int, default=20, help="attempts (3s apart) for read-only checks and steps with an expected HTTP status")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config))
    if a.path not in cfg["paths"]:
        print(f"unknown path {a.path}; have {list(cfg['paths'])}", file=sys.stderr)
        return 2
    defaults = cfg.get("defaults", {})
    work = Path(a.workdir).resolve()
    (work / "steps").mkdir(parents=True, exist_ok=True)
    envf, cwdf = work / "env.sh", work / "cwd"
    if not envf.exists():
        envf.write_text("")
        cwdf.write_text(str(work))

    results, failed = [], False
    pages = cfg["paths"][a.path]["pages"]
    if a.phase == "cleanup":
        # A reader cleans up the guide they finished last first. Cleanup keeps going
        # after a failed step so every broken cleanup command is reported.
        pages = list(reversed(pages))
    for page_cfg in pages:
        page = page_cfg["page"]
        blocks, groups = docs_blocks.load(a.docs_root, page, a.docs_tests_root, cfg.get("version", "latest"))
        blocks = [b.__dict__ for b in blocks]
        chosen = choose_tabs(groups, page_cfg.get("prefer_tabs", []))
        skip_sections = merged(defaults, page_cfg, "skip_sections", [])
        cleanup_sections = merged(defaults, page_cfg, "cleanup_sections", ["Cleanup"])
        skip_patterns = merged(defaults, page_cfg, "skip_patterns", [])
        background = defaults.get("background", []) + page_cfg.get("background", [])
        replace = page_cfg.get("replace", [])
        print(f"::group::{a.phase}: {page} (tabs: {json.dumps({groups[g][0] if groups[g] else g: c for g, c in chosen.items()})})" if GH else f"== {a.phase}: {page}")
        for b in blocks:
            if b["kind"] != "command" or not in_chosen_tabs(b, chosen):
                continue
            if a.phase == "main" and under(b, skip_sections):
                continue
            if a.phase == "cleanup" and not under(b, cleanup_sections):
                continue
            step_id = f"{len(results):03d}"
            rec = {"id": step_id, "page": page, "block": b["index"], "line": b["line"],
                   "headings": b["headings"], "tabs": [t["name"] for t in b["tabs"]],
                   "code": b["code"], "expected_status": b["expected_status"], "notes": []}
            if b["mislabelled"]:
                rec["notes"].append(f"fence is labelled `{b['lang']}` but the block is a shell command")
            if failed and a.phase == "main":
                rec["status"] = "not-run"
                results.append(rec)
                continue
            if any(re.search(p, b["code"], re.M) for p in skip_patterns):
                rec["status"] = "skipped"
                rec["notes"].append("matches a skip_patterns rule")
                results.append(rec)
                continue
            code, notes = transform(b["code"], background, replace, step_id, work)
            rec["notes"] += notes
            rec["ran"] = code
            script = work / "steps" / f"{step_id}.sh"
            script.write_text(code + "\n")
            print(f"--- step {step_id} [{' > '.join(b['headings'])}] {page}:{b['line']}\n{code}")
            if a.dry_run:
                rec["status"] = "dry-run"
                results.append(rec)
                continue
            lines = [l for l in code.replace("\\\n", " ").split("\n") if l.strip() and not l.strip().startswith("#")]
            readonly = bool(lines) and all(READONLY_RE.match(l) for l in lines)
            attempts = a.retries if (b["expected_status"] or readonly) else 1
            for attempt in range(1, attempts + 1):
                t0 = time.time()
                rc, out = run_step(script, work, envf, cwdf, work / "steps" / f"{step_id}.out", a.timeout)
                rec.update(rc=rc, attempts=attempt, seconds=round(time.time() - t0, 1), output=out[-4000:])
                if rc == 0 and b["expected_status"]:
                    m = HTTP_STATUS_RE.search(out)
                    got = m.group(1) if m else None
                    rec["actual_status"] = got
                    if got != b["expected_status"]:
                        rc = rec["rc"] = 99
                if rc == 0 or attempt == attempts:
                    break
                time.sleep(3)
            print(out)
            if rc == 0:
                rec["status"] = "passed"
                if rec.get("attempts", 1) > 1:
                    rec["notes"].append(f"passed on attempt {rec['attempts']} (re-run while resources came up; the page has no wait step here)")
                if b.get("expected_output") and b["expected_status"]:
                    drift = header_drift(b["expected_output"], out)
                    rec["notes"] += drift
                    for d in drift:
                        if GH:
                            print(f"::warning title=Example output drift ({page})::{gh_escape(d)}")
            else:
                rec["status"] = "failed"
                failed = True
                why = (f"expected HTTP {b['expected_status']} (from the page's example output), got {rec.get('actual_status')}"
                       if rc == 99 else f"exit code {rc}")
                rec["reason"] = why
                if GH:
                    print(f"::error title=Docs step failed: {page}::{gh_escape(f'Step under {chr(34)}{' > '.join(b['headings'])}{chr(34)} failed ({why}). Command: ' + b['code'][:500])}")
            results.append(rec)
        if GH:
            print("::endgroup::")

    report = {"path": a.path, "phase": a.phase, "failed": failed, "steps": results}
    if a.report:
        Path(a.report).write_text(json.dumps(report, indent=2))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    lines = [f"### `{a.path}` ({a.phase})", "", "| # | Page | Section | Result | Notes |", "|---|---|---|---|---|"]
    for r in results:
        res = r["status"] + (f" ({r.get('reason')})" if r.get("reason") else "")
        if r.get("attempts", 1) > 1:
            res += f", {r['attempts']} attempts"
        notes = "; ".join(r["notes"]).replace("|", "\\|")
        lines.append(f"| {r['id']} | `{r['page'].split('/latest/')[-1]}` | {' > '.join(r['headings'])} | {res} | {notes} |")
    text = "\n".join(lines) + "\n\n"
    if summary:
        with open(summary, "a") as fh:
            fh.write(text)
    else:
        print(text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
