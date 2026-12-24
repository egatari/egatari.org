#!/usr/bin/env python3
"""Write Egatari Studio's current numbers into the assembled site.

The pages carry placeholders instead of numbers typed by hand:

    {{studio:parts}}           how many parts the parts library has
    {{studio:parts-library}}   the version of that parts library

Both come from the newest full release of egatari/egatari-studio (not a
prerelease): `default` in components2.lock.json names the parts library, and
vendor/components-2/manifest-<version>.json, checked against the SHA-256 in the
lock, lists its parts. This is the one place that says what counts as a part:
an entry of kind "element". Libraries that parts use inside are not counted.

The build stops when a value cannot be read, or when a page has a placeholder
that is unknown, or when a page listed in PAGES has lost one; the site never
shows an old or an empty number.

    python3 tools/studio-stats.py <built site>     fill the placeholders
    python3 tools/studio-stats.py --print          show the values only
    python3 tools/studio-stats.py --self-test      no network

Reads GITHUB_TOKEN when it is set (API rate limit). Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = "egatari/egatari-studio"
PAGES = ["index.html", "en/index.html"]
KEYS = {"parts", "parts-library"}
MARK = re.compile(r"\{\{\s*studio:([^{}]*?)\s*\}\}")
VERSION = re.compile(r"\d+\.\d+\.\d+")


def fail(msg: str):
    raise SystemExit(f"studio-stats: {msg}")


def get(url: str, token: str | None = None) -> bytes:
    head = {"User-Agent": "egatari-org-build"}
    if token:
        head["Authorization"] = f"Bearer {token}"
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError) as e:
            if i == 2 or (isinstance(e, urllib.error.HTTPError) and e.code == 404):
                fail(f"cannot read {url}: {e}")
            time.sleep(3 * (i + 1))
    raise AssertionError


def count(lock: dict, manifest: bytes) -> dict[str, str]:
    """The values, from the lock and the bytes of the manifest it names."""
    v = lock.get("default")
    entry = lock.get("catalogues", {}).get(v)
    if not isinstance(v, str) or not VERSION.fullmatch(v) or not entry:
        fail(f"components2.lock.json has no usable default ({v!r})")
    if hashlib.sha256(manifest).hexdigest() != entry.get("manifestSha256"):
        fail(f"the manifest of {v} is not the one the lock records")
    parts = json.loads(manifest).get("components") or {}
    odd = sorted(k for k, c in parts.items() if c.get("kind") not in ("element", "library"))
    if odd:
        fail(f"unknown kind in the manifest of {v}: {', '.join(odd)}")
    n = sum(c["kind"] == "element" and not c.get("withdrawn") for c in parts.values())
    if n < 1:
        fail(f"no parts in the manifest of {v}")
    return {"parts": str(n), "parts-library": v}


def fetch() -> tuple[str, dict[str, str]]:
    release = json.loads(get(f"https://api.github.com/repos/{REPO}/releases/latest", os.environ.get("GITHUB_TOKEN")))
    tag = release.get("tag_name") or ""
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        fail(f"the newest release has an unexpected tag {tag!r}")
    raw = f"https://raw.githubusercontent.com/{REPO}/{tag}/"
    lock = json.loads(get(raw + "components2.lock.json"))
    v = str(lock.get("default"))
    if not VERSION.fullmatch(v):
        fail(f"components2.lock.json has no usable default ({v!r})")
    return tag, count(lock, get(f"{raw}vendor/components-2/manifest-{v}.json"))


def fill(html: str, values: dict[str, str], name: str) -> str:
    unknown = sorted({k for k in MARK.findall(html)} - set(values))
    if unknown:
        fail(f"{name}: unknown placeholder {', '.join(unknown)}")
    return MARK.sub(lambda m: values[m[1]], html)


def write(site: Path, values: dict[str, str]) -> None:
    for page in PAGES:
        found = set(MARK.findall((site / page).read_text(encoding="utf-8")))
        if KEYS - found:
            fail(f"{page}: placeholder missing: {', '.join(sorted(KEYS - found))}")
    for page in PAGES:
        f = site / page
        out = fill(f.read_text(encoding="utf-8"), values, page)
        if "{{studio" in out:
            fail(f"{page}: a placeholder was left")
        f.write_text(out, encoding="utf-8")


def self_test() -> None:
    import tempfile

    def stops(fn) -> bool:
        try:
            fn()
        except SystemExit:
            return True
        return False

    def pair(parts: dict, default="2.28.1"):
        m = json.dumps({"components": parts}).encode()
        return {"default": default, "catalogues": {default: {"manifestSha256": hashlib.sha256(m).hexdigest()}}}, m

    good = {"bars": {"kind": "element"}, "pie": {"kind": "element"}, "old": {"kind": "element", "withdrawn": True}, "base": {"kind": "library"}}
    lock, m = pair(good)
    values = count(lock, m)
    assert values == {"parts": "2", "parts-library": "2.28.1"}, values
    assert stops(lambda: count(lock, m + b" ")), "changed manifest"
    assert stops(lambda: count({"default": "9.9.9", "catalogues": {}}, m)), "default not in the lock"
    assert stops(lambda: count(*pair({"base": {"kind": "library"}}))), "no parts"
    assert stops(lambda: count(*pair({"x": {"kind": "widget"}}))), "unknown kind"
    with tempfile.TemporaryDirectory() as d:
        site = Path(d)
        (site / "en").mkdir()
        page = "<b>{{studio:parts}}</b> ({{ studio:parts-library }})"
        for p in PAGES:
            (site / p).write_text(page, encoding="utf-8")
        write(site, values)
        assert all((site / p).read_text(encoding="utf-8") == "<b>2</b> (2.28.1)" for p in PAGES)
        assert stops(lambda: write(site, values)), "placeholders gone"
        (site / PAGES[0]).write_text(page + "{{studio:users}}", encoding="utf-8")
        (site / PAGES[1]).write_text(page, encoding="utf-8")
        assert stops(lambda: write(site, values)), "unknown placeholder"
    print("studio-stats self-test: ok")


def main(argv: list[str]) -> None:
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) != 1:
        raise SystemExit(__doc__)
    tag, values = fetch()
    if argv[0] != "--print":
        write(Path(argv[0]), values)
    print(f"Egatari Studio {tag}: " + ", ".join(f"{k} {v}" for k, v in values.items()))


if __name__ == "__main__":
    main(sys.argv[1:])
