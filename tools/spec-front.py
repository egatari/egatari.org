#!/usr/bin/env python3
"""Fix the spec's front page after the build moves it from / to /spec/.

The spec repository renders its README as /index.html. egatari.org serves its own
landing page at / and moves the spec's front page to /spec/index.html, so every
relative link on that page (logo/, schema/, fixtures/, egatari-1.0.html, ...) would
now resolve under /spec/ and 404. This rewrites, in that one file only:

- relative href, src and srcset values to "../<value>" (the same target as before
  the move). Absolute URLs, root-relative paths, in-page anchors, mailto:, data:
  and values already starting with ../ are left alone.
- a link to a folder that has no index page in the built site (schema/, logo/) to
  that folder in the spec repository at the tag the site was built from, since the
  site has nothing to serve there.
- the canonical link and og:url from the site root to https://egatari.org/spec/.

    python3 tools/spec-front.py _site/spec/index.html <spec tag>
    python3 tools/spec-front.py --self-test

Standard library only.
"""
import os
import re
import sys

SITE = "https://egatari.org/"
SPEC_URL = SITE + "spec/"
REPO = "https://github.com/egatari/egatari-spec/tree/"
KEEP = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|/|#|\.\./|\?)")
CTX = {"site": None, "tag": None}


def fix_url(u):
    u2 = u.strip()
    if not u2 or KEEP.match(u2):
        return u
    site, tag = CTX["site"], CTX["tag"]
    if site and tag and u2.endswith("/") and not os.path.exists(os.path.join(site, u2, "index.html")):
        return REPO + tag + "/" + u2.rstrip("/")
    return "../" + u2


def fix_srcset(v):
    out = []
    for part in v.split(","):
        bits = part.strip().split(None, 1)
        if not bits:
            continue
        bits[0] = fix_url(bits[0])
        out.append(" ".join(bits))
    return ", ".join(out)


ATTR = re.compile(r'(\s(?:href|src|srcset)=)(["\'])(.*?)\2', re.S)
CANON = re.compile(r'(<link\b[^>]*\brel=(["\'])canonical\2[^>]*\bhref=)(["\'])' + re.escape(SITE) + r'(?:index\.html)?\3', re.I)
CANON2 = re.compile(r'(<link\b[^>]*\bhref=)(["\'])' + re.escape(SITE) + r'(?:index\.html)?\2([^>]*\brel=(["\'])canonical\4)', re.I)
OGURL = re.compile(r'(<meta\b[^>]*\bproperty=(["\'])og:url\2[^>]*\bcontent=)(["\'])' + re.escape(SITE) + r'(?:index\.html)?\3', re.I)


def rewrite(html):
    def attr(m):
        name = m.group(1).strip().rstrip("=")
        val = fix_srcset(m.group(3)) if name == "srcset" else fix_url(m.group(3))
        return m.group(1) + m.group(2) + val + m.group(2)
    # canonical and og:url first (absolute, so the relative rewrite leaves them alone anyway)
    html = CANON.sub(lambda m: m.group(1) + m.group(3) + SPEC_URL + m.group(3), html)
    html = CANON2.sub(lambda m: m.group(1) + m.group(2) + SPEC_URL + m.group(2) + m.group(3), html)
    html = OGURL.sub(lambda m: m.group(1) + m.group(3) + SPEC_URL + m.group(3), html)
    return ATTR.sub(attr, html)


def self_test():
    src = (
        '<link rel="canonical" href="https://egatari.org/">'
        '<meta property="og:url" content="https://egatari.org/">'
        '<link href="https://egatari.org/" rel="canonical">'
        '<img src="logo/mark-light.svg"><source srcset="logo/a.svg 1x, logo/b.svg 2x">'
        '<a href="egatari-1.0.html">s</a><a href="schema/">x</a><a href="#status">a</a>'
        '<a href="/gallery/">g</a><a href="https://example.org/">e</a><a href="../x">u</a>'
        '<a href="mailto:a@example.org">m</a><link rel="stylesheet" href="/assets/css/style.css">'
    )
    want = (
        '<link rel="canonical" href="https://egatari.org/spec/">'
        '<meta property="og:url" content="https://egatari.org/spec/">'
        '<link href="https://egatari.org/spec/" rel="canonical">'
        '<img src="../logo/mark-light.svg"><source srcset="../logo/a.svg 1x, ../logo/b.svg 2x">'
        '<a href="../egatari-1.0.html">s</a><a href="../schema/">x</a><a href="#status">a</a>'
        '<a href="/gallery/">g</a><a href="https://example.org/">e</a><a href="../x">u</a>'
        '<a href="mailto:a@example.org">m</a><link rel="stylesheet" href="/assets/css/style.css">'
    )
    got = rewrite(src)
    assert got == want, "\n" + got + "\n" + want
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "fixtures"))
        open(os.path.join(d, "fixtures", "index.html"), "w").close()
        CTX.update(site=d, tag="wd-2026-12-12")
        got = rewrite('<a href="schema/">x</a><a href="fixtures/">f</a><img src="logo/a.svg">')
        CTX.update(site=None, tag=None)
    want = '<a href="https://github.com/egatari/egatari-spec/tree/wd-2026-12-12/schema">x</a><a href="../fixtures/">f</a><img src="../logo/a.svg">'
    assert got == want, "\n" + got + "\n" + want
    print("spec-front: self-test ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
        sys.exit(0)
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    p, tag = sys.argv[1], sys.argv[2]
    CTX.update(site=os.path.dirname(os.path.dirname(os.path.abspath(p))), tag=tag)
    with open(p, encoding="utf-8") as f:
        html = f.read()
    new = rewrite(html)
    with open(p, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"spec-front: rewrote {p}")
