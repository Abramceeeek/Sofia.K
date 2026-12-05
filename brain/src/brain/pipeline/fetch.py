"""Official pages, fetched politely and stored as text outside the repository (batch 12, m374).

- robots.txt is honoured; one request at a time with a pause; a plain research user agent, no personal details.
- The home page, then up to `MAX_SUB` same-site pages whose link names the visit (opening, hours, prices, tickets,
  plan your visit, accessibility).
- Each page's text is stored under the cache directory by its SHA-256 (copyrighted text never enters the repo);
  the manifest records the URL, hash, length, date and status. A page that refuses is recorded as not read, and
  never filled from elsewhere (the checked layer's rule).
"""

from __future__ import annotations

import hashlib
import re
import time
import urllib.robotparser
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

UA = "ODYS-research/0.1 (place facts from official pages)"
MAX_SUB = 3
PAUSE_S = 1.0
VISIT = re.compile(r"visit|opening|hours|times|price|ticket|admission|plan[- ]your|accessib|getting[- ]here|faq",
                   re.I)


def page_text(html: str) -> tuple[str, list[tuple[str, str]]]:
    """(visible text, links as (href, text)) from an HTML page, scripts and styles removed."""
    import lxml.html
    doc = lxml.html.fromstring(html)
    for bad in doc.xpath("//script|//style|//noscript|//svg"):
        bad.drop_tree()
    links = [(a.get("href") or "", " ".join(a.text_content().split())) for a in doc.xpath("//a[@href]")]
    text = " ".join(doc.text_content().split())
    return text, links


def _allowed(url: str, cache: dict) -> bool:
    root = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
    if root not in cache:
        rp = urllib.robotparser.RobotFileParser(root + "/robots.txt")
        try:
            import httpx
            r = httpx.get(root + "/robots.txt", headers={"User-Agent": UA}, timeout=15, follow_redirects=True)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception:  # noqa: BLE001
            rp.parse([])
        cache[root] = rp
    return cache[root].can_fetch(UA, url)


def fetch_site(url: str, cache_dir: Path, robots: dict | None = None) -> list[dict]:
    """The manifest entries for one official site: the home page and its visit pages."""
    import httpx
    robots = {} if robots is None else robots
    cache_dir.mkdir(parents=True, exist_ok=True)
    out, todo, seen = [], [url], set()
    while todo and len(out) < 1 + MAX_SUB:
        u = todo.pop(0)
        if u in seen:
            continue
        seen.add(u)
        entry = {"url": u, "fetched": date.today().isoformat()}
        if not _allowed(u, robots):
            out.append({**entry, "status": "not read: robots.txt"})
            continue
        try:
            r = httpx.get(u, headers={"User-Agent": UA}, timeout=20, follow_redirects=True)
        except Exception as e:  # noqa: BLE001
            out.append({**entry, "status": f"not read: {type(e).__name__}"})
            time.sleep(PAUSE_S)
            continue
        time.sleep(PAUSE_S)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            out.append({**entry, "status": f"not read: HTTP {r.status_code}"})
            continue
        text, links = page_text(r.text)
        sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        (cache_dir / f"{sha}.txt").write_text(text, encoding="utf-8")
        out.append({**entry, "final_url": str(r.url), "status": "read", "sha256": sha, "chars": len(text)})
        if u == url:   # the home page's visit links, same site only
            todo += [x for x in visit_links(url, str(r.url), links) if x not in seen]
    return out


def fetch_page(url: str, cache_dir: Path, robots: dict | None = None) -> tuple[dict, list[tuple[str, str]]]:
    """m380: one official page (a directory or an organisation's statement), politely: (its manifest entry, its
    links). The same rules as `fetch_site`: robots.txt, a pause, HTML only, the text stored by hash."""
    import httpx
    robots = {} if robots is None else robots
    cache_dir.mkdir(parents=True, exist_ok=True)
    entry = {"url": url, "fetched": date.today().isoformat()}
    if not _allowed(url, robots):
        return {**entry, "status": "not read: robots.txt"}, []
    try:
        r = httpx.get(url, headers={"User-Agent": UA}, timeout=20, follow_redirects=True)
    except Exception as e:  # noqa: BLE001
        time.sleep(PAUSE_S)
        return {**entry, "status": f"not read: {type(e).__name__}"}, []
    time.sleep(PAUSE_S)
    if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
        return {**entry, "status": f"not read: HTTP {r.status_code}"}, []
    text, links = page_text(r.text)
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    (cache_dir / f"{sha}.txt").write_text(text, encoding="utf-8")
    return {**entry, "final_url": str(r.url), "status": "read", "sha256": sha, "chars": len(text)}, links


def visit_links(url: str, final_url: str, links: list[tuple[str, str]]) -> list[str]:
    """The visit pages to read next: same site, a visit word in the link, and, when the venue's address is a page on a
    shared site (English Heritage's /visit/places/wellington-arch), under that page's own path. Measured in the first
    run: from Wellington Arch's page the crawler followed links to Stonehenge and Battle Abbey."""
    base = urlparse(final_url)
    prefix = base.path.rstrip("/") if base.path.strip("/") else ""
    out = []
    for href, label in links:
        full = urljoin(final_url, href).split("#")[0]
        f = urlparse(full)
        if f.netloc != base.netloc or not (VISIT.search(label) or VISIT.search(href)):
            continue
        if prefix and not f.path.startswith(prefix):
            continue
        if full not in out:
            out.append(full)
    return out
