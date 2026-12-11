#!/usr/bin/env python3
"""Expand an agentgateway docs page and split it into code blocks.

Reuse/include/version shortcodes are expanded with the Extractor from
solo-io/docs-tests (pinned checkout, passed with --docs-tests-root or the
DOCS_TESTS_ROOT env var). Everything else (tabs, fences, example output
pairing) is parsed here so the factory scripts do not depend on docs-tests'
scenario annotations.

  python3 docs_blocks.py --docs-root website --docs-tests-root docs-tests \
      kubernetes/latest/documentation/quickstart/install.md
"""
import argparse
import html
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

COMMAND_LANGS = {"sh", "bash", "shell", "zsh"}
OUTPUT_LANGS = {"", "console", "text", "txt", "output", "plaintext"}
CONFIG_LANGS = {"yaml", "yml", "json"}
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([A-Za-z0-9_+-]*)")
TABS_OPEN_RE = re.compile(r"\{\{<\s*tabs\b")
TABS_CLOSE_RE = re.compile(r"\{\{<\s*/tabs\s*>\}\}")
TAB_OPEN_RE = re.compile(r"\{\{[%<]\s*tab\s+name=\"([^\"]*)\"")
TAB_CLOSE_RE = re.compile(r"\{\{[%<]\s*/tab\s*[%>]\}\}")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*(\{#.*\})?\s*$")
HTTP_STATUS_RE = re.compile(r"HTTP/[0-9.]+ ([0-9]{3})")
# A yaml-labelled block that is really a shell command (heredoc etc.).
SHELLISH_FIRST_LINE = re.compile(r"^(cat|kubectl|helm|docker|curl|export|echo|mkdir)\b")


@dataclass
class Block:
    page: str
    index: int
    lang: str
    kind: str              # command | output | config | other
    code: str
    line: int              # 1-based line in the expanded page
    tabs: List[Dict] = field(default_factory=list)   # [{"group": id, "name": str, "pos": n}]
    headings: List[str] = field(default_factory=list)  # h2, h3 path
    intro: str = ""        # nearest non-empty prose line above the block
    expected_status: Optional[str] = None  # HTTP status from the paired example output
    expected_output: Optional[str] = None
    mislabelled: bool = False


def expand_page(docs_root: Path, page: Path, docs_tests_root: Path, version: str) -> str:
    sys.path.insert(0, str(docs_tests_root / "scripts"))
    from doc_test_extract import Extractor  # type: ignore

    ex = Extractor(
        docs_root,
        {"main_file": str(page), "context": {"version": version, "product": "agentgateway"}},
        docs_tests_root=docs_tests_root,
    )
    return ex._expand_text(page, page.read_text())


def parse_blocks(text: str, page: str) -> (List[Block], Dict[int, List[str]]):
    lines = text.splitlines()
    blocks: List[Block] = []
    group_stack: List[Dict] = []   # open tabs groups
    tab_stack: List[Dict] = []     # open tabs
    groups: Dict[int, List[str]] = {}
    next_group = 0
    headings = ["", "", "", "", "", ""]
    last_prose = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        m = FENCE_RE.match(line)
        if m:
            indent, fence, lang = m.group(1), m.group(2), m.group(3).lower()
            body = []
            j = i + 1
            while j < len(lines):
                if lines[j].strip().startswith(fence[0] * len(fence)) and lines[j].strip().strip(fence[0]) == "":
                    break
                raw = lines[j]
                if indent and raw.startswith(indent):
                    raw = raw[len(indent):]
                elif indent:
                    raw = raw.lstrip()
                body.append(raw)
                j += 1
            code = html.unescape("\n".join(body))
            first = next((l.strip() for l in body if l.strip() and not l.strip().startswith("#")), "")
            if lang in COMMAND_LANGS:
                kind = "command"
            elif lang in CONFIG_LANGS and SHELLISH_FIRST_LINE.match(first):
                kind = "command"
            elif lang in CONFIG_LANGS:
                kind = "config"
            elif lang in OUTPUT_LANGS or re.search(r"example (output|response|json)", last_prose, re.I):
                kind = "output"
            else:
                kind = "other"
            if lang in ("json",) and re.search(r"example (output|response|json)", last_prose, re.I):
                kind = "output"
            b = Block(
                page=page, index=len(blocks), lang=lang, kind=kind, code=code, line=i + 1,
                tabs=[dict(t) for t in tab_stack],
                headings=[h for h in headings[1:4] if h],
                intro=last_prose,
                mislabelled=(lang in CONFIG_LANGS and kind == "command"),
            )
            blocks.append(b)
            i = j + 1
            continue
        if TABS_OPEN_RE.search(line):
            groups[next_group] = []
            group_stack.append({"group": next_group})
            next_group += 1
        elif TABS_CLOSE_RE.search(line):
            if group_stack:
                group_stack.pop()
        else:
            mt = TAB_OPEN_RE.search(line)
            if mt and group_stack:
                gid = group_stack[-1]["group"]
                groups[gid].append(mt.group(1))
                tab_stack.append({"group": gid, "name": mt.group(1), "pos": len(groups[gid]) - 1})
            elif TAB_CLOSE_RE.search(line) and tab_stack:
                tab_stack.pop()
            else:
                hm = HEADING_RE.match(line)
                if hm and not line.startswith("    "):
                    lvl = len(hm.group(1))
                    headings[lvl] = hm.group(2).strip()
                    for k in range(lvl + 1, 6):
                        headings[k] = ""
                    last_prose = ""
                elif line.strip() and not line.strip().startswith("{{"):
                    last_prose = line.strip()
        i += 1

    # Pair command blocks with the example output that follows them.
    for n, b in enumerate(blocks):
        if b.kind != "command":
            continue
        for nxt in blocks[n + 1:]:
            if nxt.kind == "command":
                break
            if nxt.kind == "output" and nxt.tabs == b.tabs:
                b.expected_output = nxt.code
                sm = HTTP_STATUS_RE.search(nxt.code)
                if sm and re.search(r"\bcurl\b.*(\s-i\b|\s-v\b|--include|-I\b)", b.code):
                    b.expected_status = sm.group(1)
                break
    return blocks, groups


def load(docs_root: str, page: str, docs_tests_root: Optional[str] = None, version: str = "latest"):
    root = Path(docs_root).resolve()
    dtr = Path(docs_tests_root or os.environ.get("DOCS_TESTS_ROOT", "docs-tests")).resolve()
    path = root / "content" / "docs" / page
    text = expand_page(root, path, dtr, version)
    return parse_blocks(text, page)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs-root", default=".")
    ap.add_argument("--docs-tests-root", default=None)
    ap.add_argument("--version", default="latest")
    ap.add_argument("--expanded", action="store_true", help="print the expanded page instead of blocks")
    ap.add_argument("pages", nargs="+")
    a = ap.parse_args()
    out = []
    for p in a.pages:
        if a.expanded:
            root = Path(a.docs_root).resolve()
            print(expand_page(root, root / "content/docs" / p,
                              Path(a.docs_tests_root or os.environ.get("DOCS_TESTS_ROOT", "docs-tests")).resolve(), a.version))
            continue
        blocks, groups = load(a.docs_root, p, a.docs_tests_root, a.version)
        out.append({"page": p, "groups": groups, "blocks": [asdict(b) for b in blocks]})
    if not a.expanded:
        json.dump(out, sys.stdout, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
