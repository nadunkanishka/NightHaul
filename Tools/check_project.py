"""Repo checks that need no Unity install. Run from anywhere: python Tools/check_project.py"""
import ast
import json
import os
import posixpath
import re
import subprocess
import sys
from collections import defaultdict

META = ".meta"


def meta_errors(paths):
    """Every tracked file and folder under Assets/ needs a .meta, and every .meta needs its asset."""
    paths = {p for p in paths if p.startswith("Assets/")}
    metas = {p for p in paths if p.endswith(META)}
    files = paths - metas
    folders = set()
    for path in files:
        parent = os.path.dirname(path)
        while parent != "Assets":
            folders.add(parent)
            parent = os.path.dirname(parent)
    # Unity ignores names that start with "." or end with "~"
    assets = {a for a in files | folders if not any(n.startswith(".") or n.endswith("~") for n in a.split("/"))}
    return [f"{a}: missing .meta" for a in sorted(assets) if a + META not in metas] + [
        f"{m}: .meta without its asset" for m in sorted(metas) if m[:-5] not in assets
    ]


def guid_errors(guids):
    by_guid = defaultdict(list)
    for path, guid in guids.items():
        by_guid[guid].append(path)
    return [f"{', '.join(sorted(p))}: same guid {g}" for g, p in by_guid.items() if len(p) > 1]


def content_error(path):
    """Why a Python or JSON file does not parse, or None."""
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    try:
        ast.parse(text) if path.endswith(".py") else json.loads(text)
    except (ValueError, SyntaxError) as e:
        return f"{path}: {e}"


def headings(text):
    """The anchors GitHub gives to the headings of a Markdown file."""
    # shortcut: two headings with the same text share one anchor here, GitHub adds -1 to the second
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ +(.+?) *$", text, re.M)}


def link_errors(docs, paths):
    """Links in Markdown files to a file or heading that is not there. docs maps each path to its text."""
    # Code blocks can hold lines that only look like links or headings
    docs = {p: re.sub(r"^ *```.*?^ *```", "", t, flags=re.M | re.S) for p, t in docs.items()}
    known = set(paths)
    for path in paths:
        while path := posixpath.dirname(path):
            known.add(path)
    errors = []
    for doc, text in docs.items():
        for link in re.findall(r"\]\(([^)\s]+)\)|(?:src|href)=\"([^\"]+)\"", text):
            link = link[0] or link[1]
            if re.match(r"\w+:", link):
                continue
            file, _, anchor = link.partition("#")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(doc), file)) if file else doc
            if target not in known or (anchor and target in docs and anchor not in headings(docs[target])):
                errors.append(f"{doc}: broken link {link}")
    return errors


def self_test():
    good = ["Assets/A.meta", "Assets/A/x.cs", "Assets/A/x.cs.meta", "README.md"]
    assert meta_errors(good) == []
    assert meta_errors(good[1:]) == ["Assets/A: missing .meta"]
    assert meta_errors(good + ["Assets/y.cs.meta"]) == ["Assets/y.cs.meta: .meta without its asset"]
    assert guid_errors({"a": "1", "b": "2"}) == []
    assert guid_errors({"a": "1", "b": "1"}) == ["a, b: same guid 1"]
    docs = {"README.md": "[a](docs/a.md#b-c) [web](https://x.y) [d](docs/)", "docs/a.md": "## B: `c`\n[up](../README.md)"}
    assert link_errors(docs, list(docs)) == []
    docs["docs/a.md"] = "```\n## B: c\n```\n[x](gone.md) <img src=\"no.jpg\">"
    assert link_errors(docs, list(docs)) == [
        "README.md: broken link docs/a.md#b-c",
        "docs/a.md: broken link gone.md",
        "docs/a.md: broken link no.jpg",
    ]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, encoding="utf-8")


def main():
    self_test()
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    paths = git("ls-files", "-z").stdout.split("\0")[:-1]
    errors = meta_errors(paths)

    docs = {}
    for path in paths:
        if path.endswith(".md"):
            with open(path, encoding="utf-8") as f:
                docs[path] = f.read()
    errors += link_errors(docs, paths)

    guids = {}
    for path in paths:
        if path.endswith(META):
            with open(path, encoding="utf-8") as f:
                match = re.search(r"^guid: (\w+)", f.read(), re.M)
            if match:
                guids[path] = match[1]
            else:
                errors.append(f"{path}: no guid")
        elif path.endswith((".py", ".asmdef", ".json", ".inputactions")):
            errors += filter(None, [content_error(path)])
    errors += guid_errors(guids)

    markers = git("grep", "-nIE", "^(<<<<<<<|>>>>>>>) ")
    errors += [f"{line}: conflict marker" for line in markers.stdout.splitlines()]

    lfs = git("lfs", "fsck", "--pointers", "HEAD")
    if lfs.returncode:
        errors.append(f"Git LFS: {lfs.stdout.strip()} {lfs.stderr.strip()}")

    print("\n".join(errors) or f"OK: {len(paths)} files checked")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
