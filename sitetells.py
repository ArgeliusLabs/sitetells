#!/usr/bin/env python3
"""
sitetells: look at a website and find the little "tells" that show what
language environment the people who built and run it work in.

It separates four questions that usually get mashed together:

  1. Build environment   Who built it? (font defaults, code comments, data
                         stored in another language, template leftovers)
  2. Authoring artifacts Who wrote the content? (full-width punctuation,
                         mixed-script words, fonts pasted in from an editor)
  3. Infrastructure      Whose services does it run on? (CDNs, analytics,
                         headers, hosting, registrar)
  4. Audience support    Who is it built for? (language switchers, fallback
                         fonts, hreflang)

A site that supports Chinese readers (4) is normal. A site that presents as
English-language but whose defaults, data and comments are Chinese (1, 2) is a
very different thing. That gap is what this tool is built to surface.

Usage:
    python sitetells.py https://example.org
    python sitetells.py https://example.org --render --json out.json --md out.md
    python sitetells.py --file saved_page.html
"""

from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import os
import re
import socket
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from typing import Optional
from urllib.parse import urljoin, urlparse, unquote, parse_qs

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

import requests
from bs4 import BeautifulSoup, Comment
import tinycss2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import signatures as S  # noqa: E402

__version__ = "0.2.0"

DEFAULT_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

TIERS = [
    ("build", "Build environment (who built it)"),
    ("content", "Authoring artifacts (who wrote it)"),
    ("infra", "Infrastructure (whose services it runs on)"),
    ("timing", "Timing (when the work happens)"),
    ("support", "Audience support (who it is built for)"),
]

# ---------------------------------------------------------------------------
# Unicode script helpers
# ---------------------------------------------------------------------------
_RANGES = []
for _name, _rs in [
    ("han", [(0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x2A6DF)]),
    ("kana", [(0x3040, 0x30FF), (0x31F0, 0x31FF)]),
    ("hangul", [(0x1100, 0x11FF), (0x3130, 0x318F), (0xAC00, 0xD7AF)]),
    ("cyrillic", [(0x0400, 0x052F)]),
    ("arabic", [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)]),
    ("hebrew", [(0x0590, 0x05FF)]),
    ("thai", [(0x0E00, 0x0E7F)]),
    ("myanmar", [(0x1000, 0x109F)]),
    ("devanagari", [(0x0900, 0x097F)]),
    ("greek", [(0x0370, 0x03FF)]),
    ("latin", [(0x41, 0x5A), (0x61, 0x7A), (0xC0, 0x24F)]),
]:
    for lo, hi in _rs:
        _RANGES.append((lo, hi, _name))
_RANGES.sort()
_STARTS = [r[0] for r in _RANGES]


def char_script(ch: str) -> Optional[str]:
    cp = ord(ch)
    i = bisect.bisect_right(_STARTS, cp) - 1
    if i >= 0:
        lo, hi, name = _RANGES[i]
        if lo <= cp <= hi:
            return name
    return None


def script_counts(text: str) -> Counter:
    c = Counter()
    for ch in text:
        s = char_script(ch)
        if s:
            c[s] += 1
    return c


def han_variant(text: str) -> str:
    simp = sum(1 for ch in text if ch in S.SIMPLIFIED_ONLY)
    trad = sum(1 for ch in text if ch in S.TRADITIONAL_ONLY)
    return "zh-Hant" if trad > simp else "zh-Hans"


def cyrillic_variant(text: str) -> str:
    if re.search(r"[іїєґІЇЄҐ]", text):
        return "uk"
    return "ru"


def arabic_variant(text: str) -> str:
    if re.search(r"[ٹڈڑےں]", text):
        return "ur"
    if re.search(r"[پچژگیک]", text):
        return "fa"
    return "ar"


def region_for_text(text: str, counts: Optional[Counter] = None) -> Optional[str]:
    """Region of the dominant non-Latin script in text, or None."""
    counts = counts or script_counts(text)
    nonlatin = {k: v for k, v in counts.items() if k not in ("latin", "greek")}
    if not nonlatin:
        return None
    top = max(nonlatin, key=nonlatin.get)
    if top == "han":
        return "ja" if counts.get("kana") else han_variant(text)
    return {
        "kana": "ja", "hangul": "ko", "cyrillic": cyrillic_variant(text),
        "arabic": arabic_variant(text), "hebrew": "he", "thai": "th",
        "myanmar": "my", "devanagari": "hi",
    }.get(top)


def has_nonlatin(text: str) -> bool:
    return region_for_text(text) is not None


def label(region: Optional[str]) -> str:
    if not region:
        return "unknown"
    return S.REGION_LABELS.get(region, region)


LATIN_LANGS = {"en": "English", "fr": "French", "de": "German", "es": "Spanish", "it": "Italian",
               "pt": "Portuguese", "nl": "Dutch", "pl": "Polish", "sv": "Swedish", "fi": "Finnish",
               "da": "Danish", "no": "Norwegian", "nb": "Norwegian", "cs": "Czech", "sk": "Slovak",
               "ro": "Romanian", "hu": "Hungarian", "tr": "Turkish", "vi": "Vietnamese",
               "id": "Indonesian", "ms": "Malay", "tl": "Tagalog", "hr": "Croatian", "sl": "Slovenian",
               "lt": "Lithuanian", "lv": "Latvian", "et": "Estonian", "sq": "Albanian", "ca": "Catalan",
               "tk": "Turkmen", "uz": "Uzbek", "az": "Azerbaijani", "sw": "Swahili"}


def presents_label(content_region: str, html_lang: str = "") -> str:
    if content_region == "en":
        base = (html_lang or "en").lower().replace("_", "-").split("-")[0]
        return LATIN_LANGS.get(base, "Latin-script language")
    return label(content_region)


def lang_to_region(code: Optional[str]) -> Optional[str]:
    if not code:
        return None
    c = code.strip().lower().replace("_", "-")
    if c in S.LANG_TO_REGION:
        return S.LANG_TO_REGION[c]
    base = c.split("-")[0]
    return S.LANG_TO_REGION.get(base, base if len(base) == 2 else None)


def clip(s: str, n: int = 100) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def reg_domain(host: str) -> str:
    parts = (host or "").lower().strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in ("com", "net", "org", "gov", "edu", "co", "ac") \
            and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------
@dataclass
class Finding:
    key: str
    tier: str
    region: str
    weight: int
    title: str
    why: str
    evidence: list = field(default_factory=list)


class Findings:
    def __init__(self):
        self.items: dict[str, Finding] = {}

    def add(self, key, tier, region, weight, title, why, evidence=None):
        if not region or weight <= 0:
            return
        evidence = [e for e in (evidence or []) if e]
        k = f"{key}|{region}"
        if k in self.items:
            f = self.items[k]
            f.weight = max(f.weight, weight)
            for e in evidence:
                if e not in f.evidence:
                    f.evidence.append(e)
        else:
            self.items[k] = Finding(key, tier, region, weight, title, why, list(dict.fromkeys(evidence)))

    def all(self):
        return sorted(self.items.values(), key=lambda f: (-f.weight, f.tier, f.region))


# ---------------------------------------------------------------------------
# Fetching / collection
# ---------------------------------------------------------------------------
@dataclass
class Resp:
    url: str
    status: int = 0
    headers: dict = field(default_factory=dict)
    content: bytes = b""
    error: str = ""

    @property
    def ok(self):
        return not self.error and 200 <= self.status < 400

    def text(self):
        enc = None
        ct = self.headers.get("content-type", "")
        m = re.search(r"charset=([\w-]+)", ct, re.I)
        if m:
            enc = m.group(1)
        try:
            return self.content.decode(enc or "utf-8", errors="replace")
        except LookupError:
            return self.content.decode("utf-8", errors="replace")


import threading as _threading
import time as _time

# archive.org throttles hard (429s and dropped connections), so every Wayback request in the
# process shares one small concurrency limit, a minimum gap, and retries with backoff.
WAYBACK_CONCURRENCY = 2
WAYBACK_MIN_GAP = 1.0      # seconds between request starts
WAYBACK_RETRIES = 5
_wb_sem = _threading.BoundedSemaphore(WAYBACK_CONCURRENCY)
_wb_lock = _threading.Lock()
_wb_last = [0.0]


def set_wayback_concurrency(n: int):
    global _wb_sem, WAYBACK_CONCURRENCY
    WAYBACK_CONCURRENCY = max(1, n)
    _wb_sem = _threading.BoundedSemaphore(WAYBACK_CONCURRENCY)


def _wb_wait_turn():
    with _wb_lock:
        gap = WAYBACK_MIN_GAP - (_time.time() - _wb_last[0])
        if gap > 0:
            _time.sleep(gap)
        _wb_last[0] = _time.time()


class Fetcher:
    def __init__(self, timeout=20, ua=DEFAULT_UA, accept_language="en-US,en;q=0.9",
                 insecure=False, local_root=None, allow_remote=True, max_bytes=6_000_000):
        self.timeout = timeout
        self.local_root = local_root
        self.allow_remote = allow_remote
        self.max_bytes = max_bytes
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": ua, "Accept-Language": accept_language})
        self.s.verify = not insecure
        self.cache = {}
        self.log = []
        self.wayback_ts = None  # when set, every http(s) fetch goes through the Wayback Machine

    def get(self, url: str) -> Resp:
        if url in self.cache:
            return self.cache[url]
        if self.wayback_ts and re.match(r"https?://", url) and "archive.org" not in url:
            r = self._get_remote(f"https://web.archive.org/web/{self.wayback_ts}id_/{url}")
            r.url = url
            orig = {k[len("x-archive-orig-"):]: v for k, v in r.headers.items() if k.startswith("x-archive-orig-")}
            if orig:
                r.headers = {**orig, "content-type": r.headers.get("content-type", orig.get("content-type", ""))}
            self.cache[url] = r
            return r
        r = Resp(url)
        try:
            if url.startswith("file://") or (self.local_root and not re.match(r"https?://", url)):
                path = url[7:] if url.startswith("file://") else url
                path = unquote(path.split("?")[0].split("#")[0])
                if not os.path.isabs(path):
                    path = os.path.join(self.local_root or ".", path)
                with open(path, "rb") as fh:
                    r.content = fh.read(self.max_bytes)
                r.status = 200
                ext = os.path.splitext(path)[1].lower()
                r.headers = {"content-type": {".css": "text/css", ".js": "application/javascript",
                                              ".map": "application/json"}.get(ext, "text/html")}
            elif not self.allow_remote:
                r.error = "remote fetching disabled"
            else:
                r = self._get_remote(url)
        except Exception as e:  # noqa: BLE001
            r.error = f"{type(e).__name__}: {e}"
        self.log.append((url, r.status, r.error))
        self.cache[url] = r
        return r

    def _get_remote(self, url: str) -> Resp:
        if "archive.org/" not in url:
            return self._get_once(url)
        r = Resp(url)
        for attempt in range(WAYBACK_RETRIES):
            with _wb_sem:
                _wb_wait_turn()
                r = self._get_once(url, connect_timeout=30, read_timeout=max(self.timeout, 45))
            retry_after = 0
            if r.status == 429 or r.status >= 500:
                try:
                    retry_after = int(r.headers.get("retry-after", "0"))
                except ValueError:
                    retry_after = 0
            elif not r.error:
                return r
            elif not re.search(r"Timeout|ConnectionError|RemoteDisconnected|Max retries", r.error):
                return r
            _time.sleep(max(retry_after, 5 * (2 ** attempt)))  # 5, 10, 20, 40, 80 s
        return r

    def _get_once(self, url: str, connect_timeout=None, read_timeout=None) -> Resp:
        r = Resp(url)
        try:
            to = (connect_timeout or self.timeout, read_timeout or self.timeout)
            resp = self.s.get(url, timeout=to, stream=True, allow_redirects=True)
            r.status = resp.status_code
            r.headers = {k.lower(): v for k, v in resp.headers.items()}
            r.url = resp.url
            chunks, total = [], 0
            for chunk in resp.iter_content(65536):
                chunks.append(chunk)
                total += len(chunk)
                if total > self.max_bytes:
                    break
            r.content = b"".join(chunks)
        except Exception as e:  # noqa: BLE001
            r.error = f"{type(e).__name__}: {e}"
        return r


def wayback_lookup(url: str, timestamp: str = "") -> Optional[str]:
    """Closest Wayback snapshot timestamp for url (optionally near YYYYMMDD[hhmmss])."""
    q = f"https://archive.org/wayback/available?url={url}" + (f"&timestamp={timestamp}" if timestamp else "")
    for attempt in range(WAYBACK_RETRIES):
        try:
            with _wb_sem:
                _wb_wait_turn()
                resp = requests.get(q, timeout=(30, 60), headers={"User-Agent": f"sitetells/{__version__}"})
            if resp.status_code == 429 or resp.status_code >= 500:
                raise requests.ConnectionError(f"HTTP {resp.status_code}")
            d = resp.json()
            snap = (d.get("archived_snapshots") or {}).get("closest") or {}
            if snap.get("available") and str(snap.get("status", "200")).startswith(("2", "3")):
                return snap.get("timestamp")
            return None
        except (requests.RequestException, ValueError):
            _time.sleep(5 * (2 ** attempt))
    return None


@dataclass
class Page:
    target: str
    final_url: str = ""
    host: str = ""
    headers: dict = field(default_factory=dict)
    raw: bytes = b""
    html: str = ""
    soup: Optional[BeautifulSoup] = None
    declared_charset: str = ""
    css: list = field(default_factory=list)          # (label, text, first_party)
    css_urls: list = field(default_factory=list)
    scripts_inline: list = field(default_factory=list)
    scripts_ext: list = field(default_factory=list)  # (url, text, first_party, headers)
    resource_urls: list = field(default_factory=list)  # (url, how)
    asset_headers: list = field(default_factory=list)  # (url, headers)
    sourcemaps: list = field(default_factory=list)   # (url, json)
    rendered: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)


URL_ATTRS = ["src", "href", "data-src", "data-original", "data-lazy-src", "poster", "action",
             "data-url", "data-href", "data-bg", "background"]


def collect(target: str, fetcher: Fetcher, max_assets=25, probe_maps=False, is_file=False) -> Page:
    page = Page(target=target)
    if is_file:
        fetcher.local_root = os.path.dirname(os.path.abspath(target))
        r = fetcher.get(os.path.abspath(target))
        page.final_url = "file://" + os.path.abspath(target)
        page.host = ""
    else:
        if not re.match(r"https?://", target):
            target = "https://" + target
            page.target = target
        r = fetcher.get(target)
        page.final_url = r.url or target
        page.host = urlparse(page.final_url).hostname or ""
    if not r.ok:
        page.errors.append(f"could not fetch page: {r.error or r.status}")
        return page
    page.headers = r.headers
    page.raw = r.content
    page.soup = BeautifulSoup(r.content, "html.parser")
    page.html = str(page.soup)

    m = re.search(r"charset=([\w-]+)", r.headers.get("content-type", ""), re.I)
    meta_cs = page.soup.find("meta", charset=True)
    if meta_cs:
        page.declared_charset = meta_cs.get("charset", "")
    else:
        mh = page.soup.find("meta", attrs={"http-equiv": re.compile("content-type", re.I)})
        if mh and mh.get("content"):
            mm = re.search(r"charset=([\w-]+)", mh["content"], re.I)
            page.declared_charset = mm.group(1) if mm else ""
    if not page.declared_charset and m:
        page.declared_charset = m.group(1)

    base = page.final_url
    btag = page.soup.find("base", href=True)
    if btag:
        base = urljoin(base, btag["href"])
    site = reg_domain(page.host) if page.host else ""

    def first_party(u):
        if is_file and not re.match(r"https?://", u):
            return True
        h = urlparse(u).hostname or ""
        return bool(site) and reg_domain(h) == site

    def absu(u):
        if is_file and not re.match(r"https?://|//", u):
            return u
        return urljoin(base, u)

    # resource URLs from tags
    for tag in page.soup.find_all(True):
        for a in URL_ATTRS:
            v = tag.get(a)
            if v and isinstance(v, str) and not v.startswith(("data:", "javascript:", "#", "mailto:", "tel:")):
                page.resource_urls.append((absu(v.strip()), f"<{tag.name} {a}>"))
        ss = tag.get("srcset")
        if ss:
            for part in ss.split(","):
                u = part.strip().split(" ")[0]
                if u:
                    page.resource_urls.append((absu(u), f"<{tag.name} srcset>"))
    for meta in page.soup.find_all("meta", content=True):
        prop = (meta.get("property") or meta.get("name") or "").lower()
        if prop in ("og:image", "twitter:image", "og:url", "og:video", "og:audio"):
            page.resource_urls.append((absu(meta["content"]), f"<meta {prop}>"))

    # stylesheets
    for st in page.soup.find_all("style"):
        page.css.append(("inline <style>", st.get_text(), True))
    links = []
    for ln in page.soup.find_all("link", href=True):
        rel = " ".join(ln.get("rel") or []).lower()
        if "stylesheet" in rel or (ln.get("as") == "style"):
            links.append(absu(ln["href"]))
    # prefetch linked CSS and first-party JS in parallel (matters a lot through the Wayback Machine)
    ext_js = [absu(sc["src"]) for sc in page.soup.find_all("script", src=True)]
    prefetch = [u for u in list(dict.fromkeys(links))[:max_assets] if "fonts.googleapis" not in u]
    prefetch += [u for u in list(dict.fromkeys(ext_js))[:max_assets] if first_party(u)]
    if len(prefetch) > 1:
        import concurrent.futures as _cf
        with _cf.ThreadPoolExecutor(WAYBACK_CONCURRENCY if fetcher.wayback_ts else 8) as ex:
            list(ex.map(fetcher.get, prefetch))
    seen = set()
    queue = list(dict.fromkeys(links))[:max_assets]
    depth = {u: 0 for u in queue}
    while queue:
        u = queue.pop(0)
        if u in seen:
            continue
        seen.add(u)
        page.css_urls.append(u)
        if "fonts.googleapis" in u or "fonts.loli.net" in u:
            continue  # analysed from the URL itself
        cr = fetcher.get(u)
        if not cr.ok:
            page.errors.append(f"css {u}: {cr.error or cr.status}")
            continue
        page.asset_headers.append((u, cr.headers))
        text = cr.text()
        page.css.append((u, text, first_party(u)))
        if depth[u] < 1:
            for imp in re.findall(r"@import\s+(?:url\()?\s*['\"]?([^'\")\s;]+)", text):
                iu = urljoin(u, imp) if not is_file else os.path.join(os.path.dirname(u), imp)
                if iu not in depth:
                    depth[iu] = depth[u] + 1
                    queue.append(iu)
    for _, text, _fp in list(page.css):
        for u in re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", text):
            if not u.startswith("data:"):
                page.resource_urls.append((absu(u), "css url()"))
    for u in page.css_urls:
        page.resource_urls.append((u, "<link stylesheet>"))

    # scripts
    ext = []
    for sc in page.soup.find_all("script"):
        if sc.get("src"):
            ext.append(absu(sc["src"]))
        else:
            page.scripts_inline.append(sc.get_text())
    for u in list(dict.fromkeys(ext))[:max_assets]:
        fp = first_party(u)
        if not fp:
            continue  # third-party library code would only add noise
        jr = fetcher.get(u)
        if not jr.ok:
            page.errors.append(f"js {u}: {jr.error or jr.status}")
            continue
        page.asset_headers.append((u, jr.headers))
        page.scripts_ext.append((u, jr.text(), fp, jr.headers))

    # source maps (first-party only)
    maps = []
    for u, text, fp, hdrs in page.scripts_ext:
        mu = None
        m = re.search(r"[#@]\s*sourceMappingURL=([^\s'\"]+)\s*$", text[-600:], re.M)
        if m and not m.group(1).startswith("data:"):
            mu = urljoin(u, m.group(1)) if not is_file else os.path.join(os.path.dirname(u), m.group(1))
        elif hdrs.get("sourcemap") or hdrs.get("x-sourcemap"):
            mu = urljoin(u, hdrs.get("sourcemap") or hdrs.get("x-sourcemap"))
        elif probe_maps:
            mu = u.split("?")[0] + ".map"
        if mu:
            maps.append(mu)
    for mu in list(dict.fromkeys(maps))[:8]:
        mr = fetcher.get(mu)
        if mr.ok:
            try:
                page.sourcemaps.append((mu, json.loads(mr.text())))
            except ValueError:
                pass
    return page


# ---------------------------------------------------------------------------
# Optional: render in a real browser
# ---------------------------------------------------------------------------
JS_TAG = r"""
() => {
  const out = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (['SCRIPT','STYLE','NOSCRIPT','TEMPLATE','SVG'].includes(el.tagName)) continue;
    let t = '';
    for (const n of el.childNodes) if (n.nodeType === 3) t += n.data;
    t = t.trim();
    if (t.length < 20 || !/[A-Za-z]{3}/.test(t)) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    out.push([el, t]);
  }
  out.sort((a, b) => b[1].length - a[1].length);
  return out.slice(0, 40).map(([el, t], i) => {
    el.setAttribute('data-st-idx', String(i));
    return {idx: i, sample: t.slice(0, 90), css: getComputedStyle(el).fontFamily};
  });
}
"""

JS_QUOTES = r"""
() => {
  const res = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (res.length >= 60) break;
    if (['SCRIPT','STYLE','NOSCRIPT','TEMPLATE','TEXTAREA'].includes(el.tagName)) continue;
    const rr = el.getBoundingClientRect();
    if (!rr.width || !rr.height) continue;
    let t = '';
    for (const n of el.childNodes) if (n.nodeType === 3) t += n.data;
    if (!/[‘’“”]/.test(t) || !/[A-Za-z]{2}/.test(t)) continue;
    const cs = getComputedStyle(el);
    const s = document.createElement('span');
    s.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;letter-spacing:normal;' +
      'font-family:' + cs.fontFamily + ';font-size:' + cs.fontSize + ';font-weight:' + cs.fontWeight;
    s.textContent = '’'; el.appendChild(s);
    const curly = s.getBoundingClientRect().width;
    s.textContent = "'";
    const straight = s.getBoundingClientRect().width;
    s.remove();
    const fs = parseFloat(cs.fontSize) || 16;
    res.push({curly_em: curly / fs, straight_em: straight / fs, css: cs.fontFamily,
              sample: t.trim().slice(0, 90)});
  }
  return res;
}
"""


def render(url: str, ua: str, timeout: int) -> dict:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"error": "playwright not installed (pip install playwright && playwright install chromium)"}
    out = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(user_agent=ua, locale="en-US", timezone_id="America/New_York")
            page = ctx.new_page()
            try:
                page.goto(url, wait_until="networkidle", timeout=timeout * 1000)
            except Exception:  # noqa: BLE001
                page.goto(url, wait_until="load", timeout=timeout * 1000)
            page.wait_for_timeout(1500)
            out["html"] = page.content()
            body_text = page.evaluate("() => document.body ? document.body.innerText.slice(0, 3000) : ''")
            if re.search(r"Application error|client-side exception|ChunkLoadError|Loading chunk", body_text, re.I) \
                    or len(body_text.strip()) < 40:
                out["warning"] = ("page did not render properly in headless Chromium (app error or empty "
                                  "page); rendered-font results skipped. Static analysis still applies.")
                browser.close()
                return out
            tagged = page.evaluate(JS_TAG)
            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            cdp.send("CSS.enable")
            root = cdp.send("DOM.getDocument", {"depth": -1})["root"]["nodeId"]
            nids = cdp.send("DOM.querySelectorAll", {"nodeId": root, "selector": "[data-st-idx]"})["nodeIds"]
            fonts = []
            for nid in nids:
                try:
                    attrs = cdp.send("DOM.getAttributes", {"nodeId": nid})["attributes"]
                    idx = int(attrs[attrs.index("data-st-idx") + 1])
                    pf = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": nid})["fonts"]
                    fonts.append({"idx": idx, "fonts": pf})
                except Exception:  # noqa: BLE001
                    continue
            by_idx = {t["idx"]: t for t in tagged}
            for f in fonts:
                f.update(by_idx.get(f["idx"], {}))
            out["fonts"] = fonts
            out["quotes"] = page.evaluate(JS_QUOTES)
            browser.close()
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"
    return out


# ---------------------------------------------------------------------------
# CSS / font analysis
# ---------------------------------------------------------------------------
FONT_SIZE_KEYWORDS = {"xx-small", "x-small", "small", "medium", "large", "x-large", "xx-large",
                      "xxx-large", "smaller", "larger"}
SYSTEM_FONT_KEYWORDS = {"caption", "icon", "menu", "message-box", "small-caption", "status-bar"}


def normalize_family(name: str) -> str:
    n = name.strip().strip("'\"").strip()
    m = re.match(r"^__(.+?)(?:_Fallback)?_[0-9a-f]{5,8}$", n)  # next/font hashed names
    if m:
        n = m.group(1).replace("_", " ")
    return re.sub(r"\s+", " ", n)


def families_from_tokens(tokens) -> list:
    fams, cur = [], []
    for t in tokens:
        if t.type == "literal" and t.value == ",":
            if cur:
                fams.append(" ".join(cur))
            cur = []
        elif t.type == "string":
            cur.append(t.value)
        elif t.type == "ident":
            cur.append(t.value)
        elif t.type == "function" and t.lower_name == "var":
            args = [a for a in t.arguments if a.type not in ("whitespace", "comment")]
            if args and args[0].type == "ident":
                cur.append("var(" + args[0].value + ")")
    if cur:
        fams.append(" ".join(cur))
    return [normalize_family(f) for f in fams if f.strip()]


def families_from_font_shorthand(tokens) -> list:
    toks = [t for t in tokens if t.type not in ("whitespace", "comment")]
    for i, t in enumerate(toks):
        if t.type in ("dimension", "percentage") or (t.type == "ident" and t.lower_value in FONT_SIZE_KEYWORDS):
            j = i + 1
            if j < len(toks) and toks[j].type == "literal" and toks[j].value == "/":
                j += 2
            rest_start = j
            # find the same tokens in the original (with whitespace) to keep multi-word idents
            target = toks[rest_start:]
            if not target:
                return []
            k = tokens.index(target[0])
            return families_from_tokens(tokens[k:])
    return []


GLOBAL_SEL = re.compile(r"^(:root|html|body|\*|:host)(\s*[>\s]\s*(html|body|\*))*$")


def selector_scope(sel: str) -> str:
    s = sel.lower()
    if ":lang(" in s or "[lang" in s or "lang=" in s or "[dir" in s or ":dir(" in s or re.search(r"\.rtl\b", s):
        return "lang"
    for part in s.split(","):
        p = re.sub(r"::?(before|after|selection|placeholder)", "", part).strip()
        if p and GLOBAL_SEL.match(p):
            return "global"
    return "component"


def walk_css(css_text: str):
    """Yield (selector, kind, payload) for interesting declarations."""
    try:
        rules = tinycss2.parse_stylesheet(css_text, skip_comments=True, skip_whitespace=True)
    except Exception:  # noqa: BLE001
        return

    def rec(rules, ctx=""):
        for r in rules:
            if r.type == "qualified-rule":
                sel = tinycss2.serialize(r.prelude).strip()
                for d in tinycss2.parse_declaration_list(r.content, skip_comments=True, skip_whitespace=True):
                    if d.type != "declaration":
                        continue
                    n = d.lower_name
                    if n == "font-family":
                        yield sel, "stack", families_from_tokens(d.value)
                    elif n == "font":
                        f = families_from_font_shorthand(d.value)
                        if f:
                            yield sel, "stack", f
                    elif n.startswith("--"):
                        fams = families_from_tokens(d.value)
                        if fams and ("font" in n or any(f.lower() in S.GENERIC_FAMILIES for f in fams)):
                            yield sel, "var:" + d.name, fams
            elif r.type == "at-rule":
                kw = r.lower_at_keyword
                if kw == "font-face" and r.content:
                    info = {}
                    for d in tinycss2.parse_declaration_list(r.content, skip_comments=True, skip_whitespace=True):
                        if d.type == "declaration":
                            if d.lower_name == "font-family":
                                ff = families_from_tokens(d.value)
                                info["family"] = ff[0] if ff else ""
                            elif d.lower_name in ("src", "unicode-range"):
                                info[d.lower_name] = tinycss2.serialize(d.value).strip()
                    yield "@font-face", "fontface", info
                elif r.content is not None and kw in ("media", "supports", "layer", "document", "container", "scope"):
                    inner = tinycss2.parse_rule_list(r.content, skip_comments=True, skip_whitespace=True)
                    yield from rec(inner, ctx + "@" + kw)

    yield from rec(rules)


def classify_stack(fams: list):
    """Return (first_regional_index, region, font, kind, latin_before) or None."""
    clean = [f for f in fams if not any(p in f.lower() for p in S.ICON_FONT_PATTERNS)]
    for i, f in enumerate(clean):
        key = f.lower()
        hit = S.FONTS.get(key)
        if not hit and has_nonlatin(f):
            reg = region_for_text(f)
            hit = (reg, "font named in non-Latin script") if reg else None
        if hit:
            latin_before = [x for x in clean[:i] if not x.lower().startswith("var(")]
            return i, hit[0], f, hit[1], latin_before
    return None


def analyze_fonts(page: Page, F: Findings, content_region: str, info: dict):
    stacks = []
    fontfaces = []
    for lbl, text, fp in page.css:
        for sel, kind, payload in walk_css(text):
            if kind == "fontface":
                fontfaces.append((lbl, payload))
            else:
                stacks.append((lbl, sel, kind, payload))
    # inline style attributes and <font face>
    inline = []
    if page.soup:
        for tag in page.soup.find_all(style=True):
            m = re.search(r"font-family\s*:\s*([^;]+)", tag["style"], re.I)
            if m:
                inline.append([normalize_family(x) for x in m.group(1).split(",")])
        for tag in page.soup.find_all("font", face=True):
            inline.append([normalize_family(x) for x in tag["face"].split(",")])

    # which font variables are actually used by global (html/body/:root) rules
    global_vars = set()
    for lbl, sel, kind, fams in stacks:
        if not kind.startswith("var:") and selector_scope(sel) == "global":
            global_vars.update(f[4:-1].lower() for f in fams if f.lower().startswith("var("))
    base_name = re.compile(r"(body|base|default|main|primary|text|sans|copy|root|ui)\b|^--font(-family)?$", re.I)

    info["font_stacks"] = []
    seen_stacks = set()
    for lbl, sel, kind, fams in stacks:
        key = (sel, tuple(fams))
        if key in seen_stacks:
            continue
        seen_stacks.add(key)
        c = classify_stack(fams)
        scope = selector_scope(sel)
        if kind.startswith("var:") and scope == "global":
            vname = kind[4:].lower()
            if vname not in global_vars and not base_name.search(vname):
                scope = "component"  # e.g. --font-family-secondary: defined globally, used locally
        where = f"{sel}" + (f" ({kind[4:]})" if kind.startswith("var:") else "")
        entry = {"where": where, "source": lbl, "stack": fams, "scope": scope}
        if c:
            idx, reg, font, fkind, latin_before = c
            entry.update({"regional_font": font, "region": reg, "position": idx + 1})
            if reg == content_region:
                entry["note"] = "matches the page's own language"
                info["font_stacks"].append(entry)
                continue
            ev = f"{where} → {', '.join(fams[:6])}"
            if (reg in S.LATIN_CAPABLE_FONT_REGIONS or font.lower() in S.LATIN_CAPABLE_FONTS) and not has_nonlatin(font):
                if not latin_before and scope in ("global", "component"):
                    F.add("font-foundry", "build", reg, 2 if scope == "global" else 1,
                          f"Uses a font from a {label(reg)}-market foundry ({font})",
                          "These fonts draw Latin text natively and plenty of Western designers use "
                          "them (PT Serif and PT Sans are free on Google Fonts), so this is weak on "
                          "its own. It counts for more alongside other tells.", [ev])
                    entry["verdict"] = "regional-foundry font (weak)"
                info["font_stacks"].append(entry)
                continue
            if has_nonlatin(font):
                F.add("font-native-name", "build", reg, 7 if not latin_before else 3,
                      f"Font named in {label(reg)} characters ('{font}')",
                      "Writing a font's name in Chinese/Japanese/etc characters instead of its English "
                      "name is a habit of developers working in that language. Sites built elsewhere "
                      "that support those readers almost always use the English name.", [ev])
            if not latin_before and scope == "global":
                F.add("font-default-first", "build", reg, 8,
                      f"The site's default font starts with a {label(reg)} font ({font})",
                      "The base font stack (:root / html / body) puts a regional font ahead of any "
                      "Latin font, so on this page Latin text is drawn with that font's Latin glyphs. "
                      "That's a template or developer default. Sites that only want to support those "
                      "readers put the regional font after a Latin font or scope it with :lang(). "
                      "Side effect: curly quotes render full-width, giving the 'weird spaces' look.",
                      [ev])
                entry["verdict"] = "regional font FIRST in global default"
            elif not latin_before and scope == "component":
                F.add("font-component-first", "build", reg, 4,
                      f"Components use a {label(reg)} font first ({font})",
                      "Individual components put a regional font first. Weaker than a global "
                      "default, since a component might exist to show text in that language.", [ev])
                entry["verdict"] = "regional font first in a component"
            elif scope == "lang":
                F.add("font-lang-scoped", "support", reg, 1,
                      f"{label(reg)} font scoped to that language",
                      "Fonts switched by :lang() or [lang=...] are how sites properly support other "
                      "languages. Normal i18n, not a tell about the builder.", [ev])
                entry["verdict"] = "language-scoped (normal i18n)"
            else:
                F.add("font-fallback", "support", reg, 2 if scope == "global" else 1,
                      f"{label(reg)} font listed as a fallback ({font})",
                      "Regional fonts after a Latin font only kick in for characters the Latin font "
                      "can't draw. That's standard for sites serving those readers. Developers from "
                      "that region also add them out of habit, so on its own it can't tell you which.",
                      [ev])
                entry["verdict"] = "fallback after Latin font"
        info["font_stacks"].append(entry)

    for fams in inline:
        c = classify_stack(fams)
        if c and c[1] != content_region:
            F.add("font-inline-style", "content", c[1], 6,
                  f"Content carries inline {label(c[1])} font styling ({c[2]})",
                  "Inline font-family on content usually comes from pasting text out of an editor "
                  "(Word, WPS, WeChat editor, CMS rich-text box) set up for that language. It's a "
                  "tell about where the content was written, not who built the site.",
                  [", ".join(fams[:5])])

    for lbl, ff in fontfaces:
        fam = normalize_family(ff.get("family", ""))
        hit = S.FONTS.get(fam.lower())
        if hit and hit[0] != content_region:
            ur = ff.get("unicode-range", "")
            F.add("font-selfhosted", "support", hit[0], 2,
                  f"Self-hosted {label(hit[0])} font files ({fam})",
                  "The site serves its own copy of a regional font. CJK font files are large, so "
                  "shipping them on a non-CJK site is a deliberate choice.",
                  [f"@font-face {fam} " + (f"unicode-range {clip(ur, 40)}" if ur else "(no unicode-range)")])

    gf = []
    for u in page.css_urls + [x[0] for x in page.resource_urls]:
        if re.search(r"fonts\.(googleapis|loli\.net|font\.im|googleapis\.cn)", u):
            q = parse_qs(urlparse(u).query)
            for fam in q.get("family", []):
                for f in fam.split("|"):
                    gf.append(normalize_family(f.split(":")[0].replace("+", " ")))
    gf = list(dict.fromkeys(gf))
    info["google_fonts"] = gf
    for f in gf:
        hit = S.FONTS.get(f.lower())
        if hit and hit[0] != content_region:
            F.add("font-loaded", "support", hit[0], 1, f"Loads {label(hit[0])} web fonts",
                  "Loading a regional web font shows the site expects text in that language "
                  "somewhere. Normal for multilingual sites.", [f"Google Fonts: {f}"])


def analyze_render(page: Page, F: Findings, content_region: str, info: dict):
    r = page.rendered
    if not r or r.get("error") or r.get("warning"):
        if r and (r.get("error") or r.get("warning")):
            info["render_error"] = r.get("error") or r.get("warning")
        return
    glyphs = Counter()
    samples = defaultdict(list)
    for node in r.get("fonts", []):
        for f in node.get("fonts", []):
            fam = normalize_family(f.get("familyName", ""))
            glyphs[fam] += f.get("glyphCount", 0)
            if len(samples[fam]) < 3:
                samples[fam].append(node.get("sample", ""))
    total = sum(glyphs.values()) or 1
    info["rendered_fonts"] = [{"font": k, "share": round(v / total, 3)} for k, v in glyphs.most_common(8)]
    for fam, n in glyphs.items():
        hit = S.FONTS.get(fam.lower())
        if not hit:
            low = fam.lower()
            for k, v in S.FONTS.items():
                if low.startswith(k) or k.startswith(low):
                    hit = v
                    break
        if hit and hit[0] != content_region and n / total >= 0.25:
            F.add("render-latin-in-regional", "content", hit[0], 4,
                  f"{int(100 * n / total)}% of the Latin text is actually drawn with {fam}",
                  "Measured in a real browser: the page's main English text is rendered using a "
                  f"{label(hit[0])} font's Latin glyphs. This is what readers see.",
                  [clip(s, 80) for s in samples[fam]])
    q = r.get("quotes", [])
    wide = [x for x in q if x.get("curly_em", 0) >= 0.8]
    info["quote_check"] = {"checked": len(q), "full_width": len(wide)}
    if wide:
        reg = None
        for x in wide:
            c = classify_stack([normalize_family(t) for t in x.get("css", "").split(",")])
            if c:
                reg = c[1]
                break
        F.add("render-fullwidth-quotes", "content", reg or "zh-Hans", 3,
              f"Curly quotes render full-width in {len(wide)} of {len(q)} text blocks checked",
              "Measured: the ’ character is about 1em wide (a Latin font draws it at roughly "
              "0.25em). That's the visible 'weird spaces' around quotes and apostrophes, caused "
              "by a CJK font drawing them.",
              [f"{x['curly_em']:.2f}em: {clip(x['sample'], 70)}" for x in wide[:4]])


# ---------------------------------------------------------------------------
# Language declarations, switchers, text artifacts
# ---------------------------------------------------------------------------
def visible_text(soup: BeautifulSoup) -> str:
    s = BeautifulSoup(str(soup), "html.parser")
    for t in s(["script", "style", "noscript", "template", "svg"]):
        t.decompose()
    return s.get_text(" ")


def analyze_language(page: Page, F: Findings, info: dict) -> str:
    soup = page.soup
    html_tag = soup.find("html")
    html_lang = (html_tag.get("lang") or html_tag.get("xml:lang") or "") if html_tag else ""
    vis = visible_text(soup)
    counts = script_counts(vis)
    total = sum(counts.values()) or 1
    info["html_lang"] = html_lang
    info["page_title"] = clip(soup.title.get_text(" "), 120) if soup.title else ""
    info["visible_scripts"] = {k: round(v / total, 3) for k, v in counts.most_common(6)}
    vis_region = region_for_text(vis, counts) if counts.get("latin", 0) / total < 0.5 else "latin"
    lang_region = lang_to_region(html_lang)
    content_region = vis_region if vis_region != "latin" else (
        lang_region if lang_region and lang_region in ("en", "vi", "tr") else "en")
    if vis_region == "latin" and lang_region and lang_region not in ("en", "vi", "tr") \
            and lang_region in S.REGION_LABELS:
        # e.g. lang="zh-CN" on an English page
        F.add("lang-attr-mismatch", "build", lang_region, 8,
              f'English page declares lang="{html_lang}"',
              "The <html lang> attribute says the page is in another language while the text is "
              "Latin-script. That's almost always a template default nobody changed, which "
              "points to the template's (and usually the developer's) home language.",
              [f'<html lang="{html_lang}">'])
    info["content_region"] = content_region

    # og:locale / content-language / hreflang
    for meta in soup.find_all("meta"):
        prop = (meta.get("property") or meta.get("name") or meta.get("http-equiv") or "").lower()
        val = meta.get("content") or ""
        if prop in ("og:locale", "content-language", "language", "dc.language"):
            reg = lang_to_region(val)
            if reg and reg != content_region and reg in S.REGION_LABELS and content_region == "en":
                F.add("meta-locale", "build", reg, 5, f"{prop} declares {val}",
                      "Locale metadata says one language while the page is in another. Usually a "
                      "template or CMS default.", [f'<meta {prop}="{val}">'])
    cl = page.headers.get("content-language", "")
    reg = lang_to_region(cl.split(",")[0]) if cl else None
    if reg and reg != content_region and reg in S.REGION_LABELS:
        F.add("header-content-language", "build", reg, 4, f"Content-Language header is {cl}",
              "The server labels the response with a different language than the page content. "
              "Usually a server or framework default.", [f"Content-Language: {cl}"])
    hre = []
    for ln in soup.find_all("link", hreflang=True):
        hre.append(ln["hreflang"])
        reg = lang_to_region(ln["hreflang"])
        if reg and reg != content_region and reg in S.REGION_LABELS:
            F.add("hreflang", "support", reg, 1, f"Offers a {label(reg)} version (hreflang)",
                  "hreflang alternates are the standard way to point to translated pages.",
                  [f"hreflang={ln['hreflang']}"])
    info["hreflang"] = hre

    # charset
    cs = (page.declared_charset or "").lower()
    cmap = {"gb2312": ("zh-Hans", 7), "gbk": ("zh-Hans", 7), "gb18030": ("zh-Hans", 7),
            "big5": ("zh-Hant", 7), "shift_jis": ("ja", 6), "shift-jis": ("ja", 6),
            "euc-jp": ("ja", 6), "euc-kr": ("ko", 6), "windows-1251": ("ru", 7),
            "cp1251": ("ru", 7), "koi8-r": ("ru", 7), "koi8-u": ("uk", 7),
            "windows-1256": ("ar", 5)}
    if cs in cmap and cmap[cs][0] != content_region:
        reg, w = cmap[cs]
        F.add("charset", "build", reg, w, f"Legacy {cs.upper()} character encoding",
              "Old regional encodings like GBK or windows-1251 come from tooling and editors set "
              "up for that language. A site built from scratch elsewhere would use UTF-8.",
              [f"charset={cs}"])

    # language switcher
    offered = []
    for el in soup.find_all(["a", "button", "li", "option", "span", "div"]):
        t = el.get_text(" ", strip=True)
        if 1 < len(t) <= 22 and t in S.ENDONYMS and t not in offered:
            offered.append(t)
    if len(offered) >= 3:
        info["languages_offered"] = offered
        for t in offered:
            reg = S.ENDONYMS[t]
            if reg in S.REGION_LABELS and reg != content_region:
                F.add("switcher", "support", reg, 1, f"Language switcher offers {t}",
                      "Offering a language is audience support. The set of languages offered is "
                      "worth reading on its own: it tells you who the site is aimed at.",
                      [f"switcher: {', '.join(offered)}"])
    return content_region


FULLWIDTH = "，。、；：？！（）【】《》「」『』〔〕　～"

# Simplified forms that Japanese shinjitai also uses, so they prove nothing on a Japanese page
JA_SHARED = set("国会学体来点与万区写")


def cross_script_check(soup, vis: str, F: Findings, content_region: str):
    """Simplified-only Chinese characters inside Japanese, Korean or Traditional Chinese text."""
    title = soup.title.get_text(" ") if soup.title else ""
    metas = " ".join(m.get("content", "") for m in soup.find_all("meta", content=True))
    text = title + " " + metas + " " + vis
    skip = JA_SHARED if content_region == "ja" else set()
    hits = Counter(ch for ch in text if ch in S.SIMPLIFIED_ONLY and ch not in skip)
    if not hits:
        return
    examples = []
    for ch in list(hits)[:6]:
        i = text.find(ch)
        examples.append(f"'{ch}' in: {clip(text[max(0, i - 10): i + 10], 30)}")
    lang = {"ja": "Japanese", "ko": "Korean", "zh-Hant": "Traditional Chinese"}[content_region]
    distinct = len(hits)
    F.add("simplified-in-" + content_region, "content", "zh-Hans", 7 if distinct >= 3 else 4,
          f"Simplified Chinese characters inside {lang} text ({distinct} distinct)",
          f"{lang} doesn't use these character forms (Japanese writes 東 and 報, not 东 and 报). "
          "They show up when someone working in Simplified Chinese writes, machine-converts or "
          "pastes the text. Few native writers would produce them.", examples)


def analyze_text(page: Page, F: Findings, content_region: str, info: dict):
    soup = page.soup
    vis = visible_text(soup)
    info["curly_quotes"] = len(re.findall("[‘’“”]", vis))
    html_text = soup.get_text(" ")

    for rx, reg, w, tier, note in S.TEXT_MARKERS:
        for m in re.finditer(rx, html_text):
            if reg == content_region and tier == "content":
                continue
            if "date format" in note and content_region in ("ja", "zh-Hans", "zh-Hant", "ko"):
                continue  # YYYY年M月D日 is native in Japanese and Chinese
            F.add("marker:" + note, tier, reg, w, note,
                  "Registration and legal identifiers are about as close to a smoking gun as "
                  "public web data gets." if tier == "infra" else
                  "Date written in a CJK convention.", [clip(html_text[max(0, m.start() - 30):m.end() + 30], 90)])
            break

    if content_region in ("ja", "ko", "zh-Hant"):
        cross_script_check(soup, vis, F, content_region)
    if content_region != "en":
        return

    # full-width punctuation inside Latin text
    hits = []
    for m in re.finditer(f"[{FULLWIDTH}！-～]", vis):
        ctx = vis[max(0, m.start() - 12): m.end() + 12]
        if re.search(r"[A-Za-z]{2}", ctx) and not has_nonlatin(ctx.replace(m.group(0), "")):
            hits.append((m.group(0), clip(ctx, 40)))
    if hits:
        chars = Counter(h[0] for h in hits)
        reg = "ja" if (chars["「"] + chars["」"] + chars["、"]) > (chars["，"] + chars["（"] + chars["；"]) else "zh-Hans"
        F.add("fullwidth-punct", "content", reg, 7 if len(hits) >= 3 else 5,
              f"Full-width punctuation inside English text ({len(hits)}×)",
              "Characters like ， （ ） ： come from a Chinese/Japanese input method left switched "
              "on while typing English. A native English typist doesn't produce these.",
              [f"'{c}' in: {ctx}" for c, ctx in hits[:5]])

    # mixed-script words (homoglyphs)
    mixed = []
    for w in re.findall(r"[^\W\d_]{3,}", vis):
        sc = script_counts(w)
        if sc.get("latin") and (sc.get("cyrillic") or sc.get("greek")):
            mixed.append(w)
    if mixed:
        mixed_u = list(dict.fromkeys(mixed))
        F.add("mixed-script", "content", "ru", 5 if len(mixed_u) >= 3 else 2,
              f"Words mixing Latin and Cyrillic/Greek letters ({len(mixed_u)})",
              "A Cyrillic 'а' or 'с' inside an English word either comes from someone typing on a "
              "Russian-layout keyboard, or is deliberate homoglyph substitution to dodge keyword "
              "filters. Both are worth knowing.", [repr(w) for w in list(dict.fromkeys(mixed))[:6]])

    is_english = (soup.find("html").get("lang", "en") if soup.find("html") else "en").lower()[:2] in ("en", "")
    if "№" in vis and is_english:
        F.add("numero", "content", "ru", 3, "Uses the № numero sign in English text",
              "№ is standard in Russian and other Cyrillic typing, rare in English.", ["№"])
    g = len(re.findall("[«»]", vis))
    if g >= 2 and is_english:  # native punctuation in French, Russian, German, Turkish...
        F.add("guillemets", "content", "ru", 1, f"Guillemets « » in English text ({g})",
              "« » are standard quotes in Russian (also French and others). Weak on its own.", [])

    # non-Latin text in alt/title/meta while the page is English
    attrs = []
    for tag in soup.find_all(True):
        for a in ("alt", "title", "placeholder", "aria-label"):
            v = tag.get(a)
            if isinstance(v, str) and has_nonlatin(v) and len(v) < 200:
                attrs.append((f"{tag.name}[{a}]", v))
    for meta in soup.find_all("meta", content=True):
        nm = (meta.get("name") or meta.get("property") or "").lower()
        if nm in ("keywords", "description", "author", "og:title", "og:description",
                  "og:site_name", "twitter:title", "twitter:description", "application-name"):
            if has_nonlatin(meta["content"]):
                attrs.append((f"meta {nm}", meta["content"]))
    by_reg = defaultdict(list)
    vis_norm = re.sub(r"\s+", "", vis)
    for where, v in attrs:
        r = region_for_text(v)
        if re.sub(r"\s+", "", v)[:20] in vis_norm:
            continue  # just labels visible content
        if r and r != content_region:
            by_reg[r].append(f"{where}: {clip(v, 60)}")
    for r, ev in by_reg.items():
        F.add("nonlatin-attrs", "content", r, 5, f"{label(r)} text hidden in attributes/metadata ({len(ev)})",
              "Alt text, titles, keywords and other metadata nobody reads on screen are often left "
              "in the author's own language.", ev[:6])


# ---------------------------------------------------------------------------
# Comments, data layer, code strings, source maps, identifiers
# ---------------------------------------------------------------------------
def js_comments(code: str):
    for m in re.finditer(r"/\*[\s\S]{0,2000}?\*/", code):
        yield m.group(0)[2:-2]
    for m in re.finditer(r"(?<![:\"'\\/=\w(,\[!&|?])//([^\n]{0,300})(?:\n|$)", code):
        yield m.group(1)  # longer "comments" are almost always regex literals in minified code


VENDOR_PATH = re.compile(r"(?:^|/)(wp-content/plugins|wp-content/themes|wp-includes|node_modules|vendors?|bower_components|"
                         r"libs?|third[-_]?party|assets/vendor|cdn-cgi)/|jquery|bootstrap|\.bundle\.min\.", re.I)


def analyze_comments(page: Page, F: Findings, content_region: str):
    items = []
    if page.soup:
        for c in page.soup.find_all(string=lambda x: isinstance(x, Comment)):
            items.append(("HTML comment", str(c), 8))
    for lbl, text, fp in page.css:
        if fp and not VENDOR_PATH.search(lbl):
            for m in re.finditer(r"/\*([\s\S]{0,2000}?)\*/", text):
                items.append((f"CSS comment ({clip(lbl, 50)})", m.group(1), 8))
    for code in page.scripts_inline:
        for c in js_comments(code):
            items.append(("inline JS comment", c, 6))
    for u, code, fp, _ in page.scripts_ext:
        if VENDOR_PATH.search(u):
            continue  # plugin / theme / library code was written by someone else
        for c in js_comments(code):
            items.append((f"JS comment ({clip(u, 50)})", c, 6))
    by = defaultdict(list)
    wmax = defaultdict(int)
    for where, text, w in items:
        reg = region_for_text(text)
        if reg and reg != content_region:
            by[reg].append(f"{where}: {clip(text, 70)}")
            wmax[reg] = max(wmax[reg], w)
    for reg in list(wmax):
        # one comment is thin evidence (an embedded widget, a pasted snippet); several are not
        if len(by[reg]) < 2:
            wmax[reg] = 4 if wmax[reg] == 8 else 3
    for reg, ev in by.items():
        F.add("comments", "build", reg, wmax[reg], f"Developer comments written in {label(reg)} ({len(ev)})",
              "People write code comments in the language they think in. Comments in the site's "
              "own HTML/CSS/JS are one of the strongest build-environment tells there is.", ev[:6])


LOCALE_KEYS = {"zh", "zh-cn", "zh_cn", "zh-tw", "zh_tw", "zh-hk", "zh-hans", "zh-hant", "cn", "tw",
               "ja", "jp", "ko", "kr", "ru", "uk", "ua", "fa", "ar", "he", "th", "my", "vi", "tr",
               "hi", "km", "lo", "ms", "id", "en", "fr", "de", "es", "pt", "it"}
# System / taxonomy fields: if these hold another language on an English page, the
# system itself was set up in that language.
SYSTEM_FIELDS = {"category", "categoryname", "category_name", "catname", "catename", "cate",
                 "typename", "type_name", "type", "status", "statusname", "status_name", "state",
                 "tag", "tagname", "group", "groupname", "menu", "menuname", "nav",
                 "msg", "message", "errmsg", "error", "errormsg", "tip", "tips", "notice",
                 "level", "role", "rolename", "dept", "deptname", "slug", "unit", "currency"}
SYSTEM_PARENTS = re.compile(r'"(categor\w*|cat\w*|tags?|types?|status\w*|groups?|labels?|menus?|nav\w*|roles?|dept\w*)"\s*:\s*\{[^{}]{0,80}$', re.I)
# User-generated fields: another language here just means the site hosts that content.
UGC_FIELDS = {"title", "name", "content", "summary", "description", "desc", "text", "subtitle",
              "body", "excerpt", "headline", "question", "comment", "label", "option"}


def unescape_js(s: str) -> str:
    s = s.replace('\\\\"', '"').replace('\\"', '"').replace("\\/", "/")
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)


def analyze_data_layer(page: Page, F: Findings, content_region: str, info: dict, timing: list):
    if content_region != "en":
        return
    blobs = list(page.scripts_inline)
    canon, keys, trans, ugc = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for blob in blobs:
        if not re.search(r'"\s*:', blob) and '\\"' not in blob:
            continue
        txt = unescape_js(blob)
        for m in re.finditer(r'"([^"\\\n]{1,60})"\s*:\s*"([^"\\\n]{1,200})"', txt):
            k, v = m.group(1), m.group(2)
            kr = region_for_text(k)
            if kr and kr != content_region:
                keys[kr].append(f'"{clip(k, 30)}": "{clip(v, 40)}"')
            vr = region_for_text(v)
            if vr and vr != content_region:
                kl = k.lower()
                if kl in LOCALE_KEYS or re.search(r"[_-](zh|cn|tw|ja|ko|ru|fa|ar|th|my)$", kl):
                    tr = lang_to_region(re.split(r"[_-](?=(zh|cn|tw|ja|ko|ru|fa|ar|th|my)$)", kl)[-1]) or vr
                    trans[tr if tr in S.REGION_LABELS else vr].append(f'"{k}": "{clip(v, 40)}"')
                elif kl in SYSTEM_FIELDS or (kl == "name" and SYSTEM_PARENTS.search(txt[max(0, m.start() - 120):m.start()])):
                    canon[vr].append(f'"{k}": "{clip(v, 50)}"')
                elif kl in UGC_FIELDS:
                    ugc[vr].append(f'"{k}": "{clip(v, 60)}"')
        for m in re.finditer(r'"([^"\\\n]{1,60})"\s*:\s*\{', txt):
            kr = region_for_text(m.group(1))
            if kr and kr != content_region:
                keys[kr].append(f'"{clip(m.group(1), 30)}": {{…}}')
    for reg, ev in canon.items():
        ev = list(dict.fromkeys(ev))
        F.add("data-canonical", "build", reg, 8,
              f"The site's own data stores system values in {label(reg)} ({len(ev)} fields)",
              "Embedded app data (Next.js/Nuxt/JSON state) holds categories, types, statuses or "
              "messages in another language, even though the page displays English. Those are "
              "values the builders set up, not user content, so the database's native language is "
              "that one and English is a translation layer on top. A site built for English "
              "speakers that also supports this language would store English as the base.", ev[:6])
    for reg, ev in ugc.items():
        ev = list(dict.fromkeys(ev))
        F.add("data-ugc", "support", reg, 1, f"Hosts content written in {label(reg)} ({len(ev)} items)",
              "Titles or text in this language inside the site's data. That's content, not the "
              "builder's environment, but it tells you which audiences the site is aiming at.", ev[:6])
    for reg, ev in keys.items():
        ev = list(dict.fromkeys(ev))
        F.add("data-keys", "build", reg, 6, f"Data uses {label(reg)} strings as lookup keys ({len(ev)})",
              "Object keys in another language mean the code looks things up by the "
              "non-English name, so that language is the system's internal reference.", ev[:6])
    for reg, ev in trans.items():
        ev = list(dict.fromkeys(ev))
        F.add("data-translations", "support", reg, 1, f"Data includes {label(reg)} translations",
              "Translation tables keyed by locale code are ordinary i18n.", ev[:4])

    # locale defaults and time zones in code
    code = "\n".join(blobs + [c for _, c, _, _ in page.scripts_ext])
    for m in re.finditer(r"""(defaultLocale|fallbackLocale|defaultLang|defaultLanguage|fallbackLng|default_locale|DEFAULT_LANG|initialLang|locale|lang|language)['"]?\s*[:=]\s*['"]([a-zA-Z]{2}(?:[-_][a-zA-Z]{2,4})?)['"]""", code):
        key, val = m.group(1), m.group(2)
        reg = lang_to_region(val)
        if not reg or reg == content_region or reg not in S.REGION_LABELS:
            continue
        strong = key.lower() in ("defaultlocale", "fallbacklocale", "defaultlang", "defaultlanguage",
                                 "fallbacklng", "default_locale", "default_lang")
        F.add("code-locale-default" if strong else "code-locale", "build", reg, 6 if strong else 2,
              f"Code sets {key} = '{val}'",
              "A default or fallback locale in another language is the developer's working "
              "language leaking into config." if strong else
              "A locale value in code. Could be a translation entry, so weak on its own.",
              [f"{key}: '{val}'"])
    tzs = Counter(re.findall(r"""['"]((?:Asia|Europe|America|Africa|Australia|Pacific)/[A-Za-z_]+|PRC|Iran)['"]""", code))
    if 0 < len(tzs) <= 4:  # more than a handful = a timezone picker list
        for tz, n in tzs.items():
            reg = S.TZ_NAMES.get(tz)
            if reg and reg != content_region:
                F.add("code-tz", "build", reg, 5, f"Code references the {tz} time zone",
                      "A hard-coded time zone usually reflects where the developer or server is.",
                      [f"'{tz}' ×{n}"])

    # console/alert/error strings
    for m in re.finditer(r"""(console\.(?:log|error|warn|info|debug)|alert|throw new Error|Error|\$message\.\w+|message\.(?:error|success|warning|info)|toast(?:\.\w+)?)\s*\(\s*[`'"]([^`'"]{2,120})""", code):
        reg = region_for_text(m.group(2))
        if reg and reg != content_region:
            F.add("code-messages", "build", reg, 6, f"Debug/error messages written in {label(reg)}",
                  "Console logs, alerts and error messages are written for the developer, in the "
                  "developer's language.", [f"{m.group(1)}('{clip(m.group(2), 50)}')"])

    # ISO timestamps with offsets
    iso = re.findall(r"(?<!\d)(20\d\d-[01]\d-[0-3]\dT[0-2]\d:[0-5]\d(?::[0-5]\d(?:\.\d+)?)?)(Z|[+-][0-2]\d:?[0-5]\d)(?![\d:])",
                     page.html + "\n" + code)
    offs = Counter(o for _, o in iso if o != "Z")
    omap = {"+08:00": ("zh-Hans", 3, "UTC+8: China, but also Singapore, Malaysia, Philippines, HK, Taiwan, Western Australia"),
            "+03:00": ("ru", 2, "UTC+3: Moscow, but also Turkey, Saudi Arabia, East Africa, Belarus"),
            "+03:30": ("fa", 6, "UTC+3:30: Iran"),
            "+09:00": ("ko", 1, "UTC+9: Korea (North and South) or Japan")}
    for o, n in offs.items():
        oo = o if ":" in o else o[:3] + ":" + o[3:]
        if oo in omap:
            reg, w, note = omap[oo]
            F.add("iso-offset", "infra", reg, w, f"Timestamps serialized with a {oo} offset ({n}×)",
                  f"Servers write local offsets when their clock or app is set to that zone. {note}.",
                  [f"…T…{o} ×{n}"])
    scan = unescape_js(page.html + "\n" + code)
    for m in re.finditer(r"(?<!\d)(20\d\d-[01]\d-[0-3]\dT[0-2]\d:[0-5]\d(?::[0-5]\d(?:\.\d+)?)?)(Z|[+-][0-2]\d:?[0-5]\d)(?![\d:])", scan):
        stamp, off = m.group(1), m.group(2)
        km = re.search(r'"(\w{2,40})"\s*:\s*"?\$?D?$', scan[max(0, m.start() - 60):m.start()])
        key = km.group(1) if km else "timestamp"
        try:
            t = dt.datetime.fromisoformat(stamp + ("+00:00" if off == "Z" else (off if ":" in off else off[:3] + ":" + off[3:])))
            timing.append((t.astimezone(dt.timezone.utc), f"{key} {stamp}{off}"))
        except ValueError:
            pass


def analyze_sourcemaps(page: Page, F: Findings, content_region: str, info: dict):
    paths, users = [], set()
    for mu, sm in page.sourcemaps:
        srcs = sm.get("sources") or []
        contents = sm.get("sourcesContent") or []
        info.setdefault("sourcemaps", []).append({"map": mu, "sources": len(srcs)})
        for i, s in enumerate(srcs):
            for um in re.finditer(r"(?:[A-Za-z]:[\\/]+Users[\\/]+|/Users/|/home/)([^\\/]+)", s):
                users.add(um.group(1))
            reg = region_for_text(s)
            if reg and reg != content_region:
                paths.append((reg, s))
            if "node_modules" in s or i >= len(contents) or not contents[i]:
                continue
            for c in js_comments(contents[i][:400_000]):
                reg = region_for_text(c)
                if reg and reg != content_region:
                    F.add("sourcemap-comments", "build", reg, 9,
                          f"Original source code comments written in {label(reg)}",
                          "The site publishes source maps, which contain the developers' original "
                          "code. The comments in it are in this language.",
                          [f"{clip(s, 50)}: {clip(c, 60)}"])
    for reg, p in paths:
        F.add("sourcemap-paths", "build", reg, 9, f"Source file paths contain {label(reg)}",
              "Folder or file names on the developer's machine, leaked through source maps.", [clip(p, 90)])
    if users:
        info["sourcemap_usernames"] = sorted(users)


def split_ident(s: str):
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    return [t.lower() for t in re.split(r"[^A-Za-z]+", s) if t]


def analyze_identifiers(page: Page, F: Findings, content_region: str):
    if not page.soup:
        return
    raw = []
    for tag in page.soup.find_all(True):
        for a in ("class", "id", "name"):
            v = tag.get(a)
            if isinstance(v, list):
                raw.extend(v)
            elif isinstance(v, str):
                raw.append(v)
    site = reg_domain(page.host) if page.host else ""
    paths = []
    for u, _ in page.resource_urls:
        p = urlparse(u)
        if not site or reg_domain(p.hostname or "") == site or not p.hostname:
            paths.append(unquote(p.path))
    tokens = set()
    hyph = set()
    for r in raw + paths:
        tokens.update(split_ident(r))
        hyph.update(x.lower() for x in re.split(r"[/._\s?=&]+", r) if x)
    py = sorted(tokens & S.PINYIN)
    ru = sorted((tokens | hyph) & S.RU_TRANSLIT)
    if len(py) >= 2 and content_region != "zh-Hans":
        F.add("pinyin", "build", "zh-Hans", 6 if len(py) >= 5 else 4,
              f"Class names / paths written in pinyin ({len(py)})",
              "Naming things in romanized Chinese (shouye = home, denglu = login) is a habit of "
              "Chinese-speaking developers.", [", ".join(py[:12])])
    if len(ru) >= 2 and content_region not in ("ru", "uk"):
        F.add("translit", "build", "ru", 6 if len(ru) >= 5 else 4,
              f"Class names / paths in transliterated Russian ({len(ru)})",
              "Naming things in romanized Russian (glavnaya = home, novosti = news) is a habit of "
              "Russian-speaking developers.", [", ".join(ru[:12])])
    nonlatin_paths = [p for p in paths if has_nonlatin(p)]
    if nonlatin_paths and content_region == "en":
        reg = region_for_text(" ".join(nonlatin_paths))
        F.add("nonlatin-filenames", "content", reg, 5, f"Uploaded file names in {label(reg)}",
              "File names usually keep whatever the person saved them as on their own computer.",
              [clip(p, 80) for p in nonlatin_paths[:5]])


# ---------------------------------------------------------------------------
# Infrastructure
# ---------------------------------------------------------------------------
def host_matches(host: str, url: str, pattern: str) -> bool:
    if "." in pattern:
        return host == pattern or host.endswith("." + pattern)
    return pattern in url.lower()


def parse_csp_hosts(csp: str):
    hosts = []
    for directive in csp.split(";"):
        parts = directive.strip().split()
        if not parts:
            continue
        for src in parts[1:]:
            src = src.strip("'")
            if src in ("self", "none", "unsafe-inline", "unsafe-eval", "data:", "blob:", "https:", "http:",
                       "strict-dynamic", "unsafe-hashes", "wasm-unsafe-eval", "report-sample") or src.startswith(("nonce-", "sha")):
                continue
            h = re.sub(r"^\w+://", "", src).split("/")[0].split(":")[0].lstrip("*.")
            if "." in h:
                hosts.append((h, parts[0]))
    return hosts


def analyze_infra(page: Page, F: Findings, content_region: str, info: dict):
    site = reg_domain(page.host) if page.host else ""
    third = defaultdict(set)
    for u, how in page.resource_urls:
        if how.startswith(("<a ", "<area ")) or how in ("<meta og:url>",):
            continue  # a plain link to another site isn't a service the site uses
        h = (urlparse(u).hostname or "").lower()
        if h and reg_domain(h) != site:
            third[h].add(how)
    info["third_party_hosts"] = sorted(third)

    def check(host, url, how, csp=False):
        for pat, reg, w, desc in S.HOSTS:
            if host_matches(host, url, pat):
                if reg == content_region:
                    return
                if csp:
                    F.add("csp-host", "infra", reg, max(1, w - 2), f"CSP allowlists {desc}",
                          "The Content-Security-Policy is a hand-written list of outside services "
                          "the site is allowed to use. Putting one in there is a deliberate choice "
                          "by whoever runs the site, even if nothing on this page loads it yet.",
                          [f"{how}: {host}"])
                else:
                    hows = how if isinstance(how, set) else {how}
                    ev = [f"{host} ({', '.join(sorted(hows))[:60]})"]
                    if all(re.search(r"<img|srcset|og:image|twitter:image|poster|data-src|data-bg|data-original|data-lazy|background", h) for h in hows):
                        F.add("img:" + desc, "infra", reg, max(1, w - 3), f"Hotlinks images from {desc}",
                              "Images loaded straight from a regional site usually mean articles "
                              "were copied from there. That points at the content source, not at "
                              "who runs this site, so it's weighted low.", ev)
                    else:
                        F.add("host:" + desc, "infra", reg, w, f"Uses {desc}",
                              "Third-party services are picked by whoever builds and runs the site. "
                              "Region-specific analytics, CDNs and widgets reflect the tools that "
                              "team is used to (or that work from where they sit).", ev)
                return
        for tld, (reg, w) in S.TLDS.items():
            if host.endswith(tld) and reg != content_region and not csp:
                F.add("tld" + tld, "infra", reg, w, f"Loads resources from {tld} domains",
                      "Country-code domains on third-party resources.", [host])
                return

    for h, how in third.items():
        check(h, "https://" + h, how)
    for u, how in page.resource_urls:
        if how.startswith(("<a ", "<area ")):
            continue
        for pat, reg, w, desc in S.HOSTS:
            if "." not in pat and pat in u.lower() and reg != content_region:
                F.add("host:" + desc, "infra", reg, w, f"Uses {desc}", "URL pattern match.", [clip(u, 80)])
    csp = page.headers.get("content-security-policy", "")
    if page.soup:
        m = page.soup.find("meta", attrs={"http-equiv": re.compile("content-security-policy", re.I)})
        if m and m.get("content"):
            csp += ";" + m["content"]
    for h, directive in parse_csp_hosts(csp):
        check(h.lower(), "https://" + h, directive, csp=True)

    # headers
    all_headers = [("page", page.headers)] + [(u, hd) for u, hd in page.asset_headers]
    for src, hd in all_headers:
        for name, rx, reg, w, note in S.HEADERS:
            v = hd.get(name)
            if v is None or reg == content_region:
                continue
            if rx is None or re.search(rx, v, re.I):
                F.add("hdr:" + note, "infra", reg, w, f"Server headers show {note}",
                      "Response headers leak the server software and CDN vendor.",
                      [f"{name}: {clip(v, 50)} ({'page' if src == 'page' else clip(src, 40)})"])
    info["server"] = page.headers.get("server", "")

    # frameworks / CMS
    hay = page.html[:2_000_000] + "\n" + "\n".join(u for u, _ in page.resource_urls) + "\n" + \
        "\n".join(f"{k}: {v}" for k, v in page.headers.items())
    for rx, reg, w, tier, note in S.FRAMEWORKS:
        if reg == content_region:
            continue
        m = re.search(rx, hay, re.I)
        if m:
            F.add("fw:" + note, tier, reg, w, f"Built with {note}",
                  "Some CMSs, frameworks and UI kits are used almost only inside one language "
                  "community, so they say something about the builder.",
                  [clip(hay[max(0, m.start() - 30): m.end() + 30], 80)])

    # meta verification / browser hints
    if page.soup:
        for meta in page.soup.find_all("meta"):
            nm = (meta.get("name") or meta.get("property") or meta.get("http-equiv") or "").lower()
            for name, rx, reg, w, tier, note in S.META:
                if nm == name and reg != content_region and (rx is None or re.search(rx, meta.get("content", ""), re.I)):
                    F.add("meta:" + name, tier, reg, w, f'<meta name="{name}">: {note}',
                          "Browser hints and search-engine verification tags reflect which browsers "
                          "and search engines the builder cares about. Tags like renderer=webkit "
                          "only matter for browsers used in mainland China.",
                          [f'<meta name="{name}" content="{clip(meta.get("content", ""), 40)}">'])


def api_get(url, timeout=15):
    try:
        r = requests.get(url, timeout=timeout, headers={
            "User-Agent": f"sitetells/{__version__} (+https://github.com/ArgeliusLabs/sitetells)",
            "Accept": "application/rdap+json, application/json"})
        if r.status_code == 200:
            return r.json()
    except (requests.RequestException, ValueError):
        pass
    return None


def lookups(page: Page, F: Findings, content_region: str, info: dict, fetcher: Fetcher, token=None):
    if not page.host:
        return
    try:
        ips = sorted({a[4][0] for a in socket.getaddrinfo(page.host, 443)})
    except OSError as e:
        info["dns_error"] = str(e)
        return
    info["ips"] = ips
    info["ipinfo"] = []
    for ip in [i for i in ips if ":" not in i][:3]:
        d = api_get(f"https://ipinfo.io/{ip}/json" + (f"?token={token}" if token else ""))
        if not d:
            continue
        org = (d.get("org") or "").lower()
        info["ipinfo"].append({k: d.get(k) for k in ("ip", "city", "region", "country", "org")})
        if any(c in org for c in S.CDN_ORGS):
            info["behind_cdn"] = d.get("org")
            continue
        for sub, reg, w, note in S.ASN_ORGS:
            if sub in org and reg != content_region:
                F.add("asn:" + note, "infra", reg, w, f"Hosted on {note}",
                      "The network the site's IP belongs to.", [f"{ip}: {d.get('org')}"])
        cc = d.get("country")
        if cc in S.COUNTRY_TO_REGION:
            reg, w = S.COUNTRY_TO_REGION[cc]
            if reg != content_region:
                note = ("Hong Kong hosting is popular with mainland operators because it needs "
                        "no ICP licence." if cc == "HK" else "Server location.")
                F.add("geo:" + cc, "infra", reg, w, f"Server IP geolocates to {cc}", note,
                      [f"{ip}: {d.get('city')}, {cc} ({d.get('org')})"])
    # RDAP
    dom = reg_domain(page.host)
    d = api_get(f"https://rdap.org/domain/{dom}")
    if d:
        reg_name = ""
        for ent in d.get("entities", []):
            if "registrar" in ent.get("roles", []):
                for item in (ent.get("vcardArray") or [None, []])[1]:
                    if item and item[0] == "fn":
                        reg_name = item[3]
        created = next((e.get("eventDate") for e in d.get("events", []) if e.get("eventAction") == "registration"), None)
        info["registrar"] = reg_name
        info["domain_created"] = created
        low = reg_name.lower()
        for sub, reg, w, note in S.REGISTRARS:
            if sub in low and reg and reg != content_region:
                F.add("registrar", "infra", reg, w, f"Domain registered through {note}",
                      "Registrar choice reflects where the registrant is comfortable doing business "
                      "(language, payment methods). Weak to medium on its own.", [reg_name])
                break


# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------
def collect_epochs(page: Page, timing: list, fetched_at: dt.datetime):
    for u, how in page.resource_urls:
        for m in re.finditer(r"(?<!\d)(1[2-9]\d{11}|20\d{11})(?!\d)", u):
            timing.append((dt.datetime.fromtimestamp(int(m.group(1)) / 1000, dt.timezone.utc), f"ms epoch in URL: {clip(u, 70)}"))
        for m in re.finditer(r"(?<!\d)(1[2-9]\d{8}|20\d{8})(?!\d)", u):
            timing.append((dt.datetime.fromtimestamp(int(m.group(1)), dt.timezone.utc), f"epoch in URL: {clip(u, 70)}"))


def analyze_timing(timing: list, F: Findings, content_region: str, info: dict, fetched_at: dt.datetime):
    now = fetched_at
    lo = dt.datetime(2009, 1, 1, tzinfo=dt.timezone.utc)
    kept, dropped = [], 0
    for t, src in timing:
        if t < lo or t > now + dt.timedelta(days=1):
            continue
        if abs((now - t).total_seconds()) < 900:
            dropped += 1  # generated at request time (cache busters etc)
            continue
        kept.append((t, src))
    kept = sorted(set(kept))
    clusters = []
    for t, src in kept:
        if clusters and (t - clusters[-1]["end"]).total_seconds() <= 300:
            clusters[-1]["end"] = t
            clusters[-1]["sources"].append(src)
        else:
            clusters.append({"start": t, "end": t, "sources": [src]})
    info["timing"] = {"events": len(kept), "clusters": len(clusters), "dropped_request_time": dropped, "rows": []}
    if not clusters or ZoneInfo is None:
        return
    zones = [(ZoneInfo(z), name, reg) for z, name, reg in S.TIMING_ZONES]
    scores = {}
    for z, name, reg in zones:
        work = 0
        for c in clusters:
            lt = c["start"].astimezone(z)
            if lt.weekday() < 5 and 8 <= lt.hour < 19:
                work += 1
        scores[name] = (work / len(clusters), reg)
    for c in clusters[-15:]:
        row = {"utc": c["start"].strftime("%Y-%m-%d %H:%M"), "n": len(c["sources"]), "source": clip(c["sources"][0], 70)}
        for z, name, reg in zones:
            row[name] = c["start"].astimezone(z).strftime("%a %H:%M")
        info["timing"]["rows"].append(row)
    info["timing"]["workday_share"] = {k: round(v[0], 2) for k, v in scores.items()}
    kc = Counter(c["sources"][0].split(" ")[0] for c in clusters)
    info["timing"]["by_field"] = dict(kc.most_common(8))
    if len(clusters) >= 6:
        best = max(scores.items(), key=lambda kv: kv[1][0])
        us_best = max(v[0] for k, v in scores.items() if v[1] == "en")
        name, (share, reg) = best
        if reg != "en" and reg != content_region and share >= 0.75 and us_best <= 0.4:
            F.add("timing", "timing", reg, 4,
                  f"{int(share * 100)}% of {len(clusters)} activity bursts fall in {name} working hours",
                  "Timestamps embedded in uploads and data fit a workday in this zone, and don't fit "
                  "a US/UK workday. Bots, schedulers and night shifts can fake this, so treat it as "
                  "supporting evidence only.", [f"{k}: {int(v[0] * 100)}%" for k, v in scores.items()])


# ---------------------------------------------------------------------------
# Scoring and report
# ---------------------------------------------------------------------------
def score(F: Findings, content_region: str):
    table = defaultdict(lambda: defaultdict(int))
    for f in F.all():
        table[f.region][f.tier] += f.weight
    verdicts = []
    for reg, t in sorted(table.items(), key=lambda kv: -sum(kv[1].values())):
        if reg == content_region:
            continue
        b, c, i, tm, s = t["build"], t["content"], t["infra"], t["timing"], t["support"]
        level = None
        if b >= 12 or (b >= 8 and c + tm >= 4):
            level = "STRONG"
        elif b >= 6 or (b >= 3 and c >= 4) or c >= 8:
            level = "MODERATE"
        elif b > 0 or c > 0:
            level = "WEAK"
        verdicts.append({"region": reg, "label": label(reg), "build": b, "content": c, "infra": i,
                         "timing": tm, "support": s, "level": level})
    return verdicts


def bottom_line(verdicts, content_region, html_lang=""):
    lines = []
    pres = presents_label(content_region, html_lang)
    serious = [v for v in verdicts if v["level"] in ("STRONG", "MODERATE")]
    zh = [v for v in verdicts if v["region"] in ("zh-Hans", "zh-Hant") and (v["build"] or v["content"])]
    if len(zh) == 2:
        b = sum(v["build"] for v in zh)
        c = sum(v["content"] for v in zh)
        lvl = "STRONG" if b >= 12 or (b >= 8 and c >= 4) else "MODERATE" if b >= 6 else "WEAK"
        lines.append(f"Chinese-language build environment overall: {lvl} (build {b}, content {c}). "
                     "Both Simplified and Traditional characters show up in build artifacts; mixing "
                     "the two is common when one is machine-converted from the other.")
    support_only = []
    for v in verdicts:
        if v["level"] == "STRONG":
            lines.append(f"Built in a {v['label']} environment: STRONG evidence (build {v['build']}, content {v['content']}).")
        elif v["level"] == "MODERATE":
            lines.append(f"Built in a {v['label']} environment: MODERATE evidence (build {v['build']}, content {v['content']}).")
        elif v["level"] == "WEAK":
            lines.append(f"{v['label']}: a few weak build/content tells (build {v['build']}, content {v['content']}). Not enough on its own.")
        if v["infra"] >= 5:
            lines.append(f"Runs on {v['label']}-region services/infrastructure (infra {v['infra']}).")
        if v["support"] and not v["level"] and v["infra"] < 5:
            support_only.append(v["label"])
    if support_only:
        lines.append("Audience support only (no sign it was built there): " + "; ".join(support_only) + ".")
    if serious:
        names = ", ".join(v["label"] for v in serious)
        lines.insert(0, f"MISMATCH: the site presents in {pres} but its build environment points to {names}.")
    elif not lines:
        lines.append(f"Nothing points away from the site's own language ({pres}).")
    return lines


CAVEATS = [
    "Tells are evidence about the people and tools behind a site, not proof of who controls it. "
    "A Chinese dev shop or a template bought on a marketplace produces the same artifacts as a "
    "state-run operation. Corroborate before attributing.",
    "Audience-support signals (switchers, fallback fonts, hreflang) are normal for multilingual "
    "sites and are scored separately on purpose.",
    "Sites behind Cloudflare and similar CDNs hide their origin server; hosting lookups only see "
    "the CDN.",
    "Content can vary by Accept-Language, geography and login state. This run used the settings "
    "shown in the header.",
]


def build_report(target, page, F, verdicts, content_region, info, fetched_at, args):
    return {
        "tool": f"sitetells {__version__}",
        "target": target,
        "final_url": page.final_url,
        "fetched_at_utc": fetched_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "accept_language": args.accept_language,
        "page_language": {"html_lang": info.get("html_lang"), "content_region": content_region,
                          "visible_scripts": info.get("visible_scripts")},
        "bottom_line": bottom_line(verdicts, content_region, info.get("html_lang") or ""),
        "scorecard": verdicts,
        "findings": [asdict(f) for f in F.all()],
        "details": {k: v for k, v in info.items() if k not in ("html_lang", "visible_scripts", "content_region")},
        "errors": page.errors,
        "caveats": CAVEATS,
    }


class C:
    on = sys.stdout.isatty()

    @staticmethod
    def w(code, s):
        return f"\033[{code}m{s}\033[0m" if C.on else s


def print_report(rep, verbose=False):
    w = print
    w(C.w("1", f"sitetells report: {rep['target']}"))
    w(f"  final URL     {rep['final_url']}")
    w(f"  fetched       {rep['fetched_at_utc']}  (Accept-Language: {rep['accept_language']})")
    pl = rep["page_language"]
    scripts = ", ".join(f"{k} {int(v * 100)}%" for k, v in (pl.get("visible_scripts") or {}).items())
    w(f"  page language html lang=\"{pl.get('html_lang') or ''}\"; visible text: {scripts}")
    w(f"  presents as   {presents_label(pl['content_region'], pl.get('html_lang') or '')}")
    if rep["details"].get("wayback_snapshot"):
        w(f"  WAYBACK       archived snapshot {rep['details']['wayback_snapshot']} (hosting lookups skipped)")
    if rep["errors"]:
        w(C.w("33", f"  errors        {len(rep['errors'])} (see JSON)"))
    w("")
    w(C.w("1", "BOTTOM LINE"))
    for ln in rep["bottom_line"]:
        col = "31" if ln.startswith("MISMATCH") or "STRONG" in ln else ("33" if "MODERATE" in ln else "0")
        w("  " + C.w(col, ln))
    w("")
    if rep["scorecard"]:
        w(C.w("1", "SCORECARD") + "  (sum of finding weights per tier)")
        w(f"  {'region':42} {'build':>5} {'content':>7} {'infra':>5} {'timing':>6} {'support':>7}  level")
        for v in rep["scorecard"]:
            w(f"  {v['label'][:42]:42} {v['build']:>5} {v['content']:>7} {v['infra']:>5} {v['timing']:>6} {v['support']:>7}  {v['level'] or '-'}")
        w("")
    findings = rep["findings"]
    for tier, title in TIERS:
        fs = [f for f in findings if f["tier"] == tier]
        if not fs:
            continue
        w(C.w("1", title.upper()))
        for f in fs:
            w(f"  [{f['weight']:>2}] {C.w('36', f['title'])}  ({label(f['region'])})")
            w(f"       {f['why']}")
            for e in f["evidence"][: (20 if verbose else 3)]:
                w(f"       - {e}")
            if not verbose and len(f["evidence"]) > 3:
                w(f"       - … {len(f['evidence']) - 3} more (use --verbose or JSON)")
        w("")
    d = rep["details"]
    stacks = [s for s in d.get("font_stacks", []) if s.get("regional_font")]
    if stacks:
        w(C.w("1", "FONT STACKS WITH REGIONAL FONTS"))
        for s in stacks[: (40 if verbose else 8)]:
            w(f"  {clip(s['where'], 45):45} #{s['position']} {s['regional_font']:22} {s.get('verdict') or s.get('note', '')}")
        w("")
    if d.get("rendered_fonts"):
        w(C.w("1", "RENDERED FONTS (main text, real browser)"))
        for rf in d["rendered_fonts"]:
            w(f"  {rf['font']:30} {int(rf['share'] * 100)}% of glyphs")
        if d.get("quote_check"):
            q = d["quote_check"]
            w(f"  curly quotes: {q['full_width']} of {q['checked']} text blocks render them full-width")
        w("")
    if d.get("render_error"):
        w(C.w("33", f"render: {d['render_error']}"))
        w("")
    t = d.get("timing") or {}
    if t.get("rows"):
        w(C.w("1", f"TIMING ({t['events']} timestamps in {t['clusters']} activity bursts; {t['dropped_request_time']} request-time stamps ignored)"))
        zones = [n for _, n, _ in S.TIMING_ZONES]
        show = ["Beijing (UTC+8)", "Moscow (UTC+3)", "Tehran (UTC+3:30)", "US Eastern"]
        w("  " + f"{'UTC':17}" + "".join(f"{z.split(' (')[0]:>12}" for z in show) + "  source")
        for r in t["rows"]:
            w("  " + f"{r['utc']:17}" + "".join(f"{r[z]:>12}" for z in show) + f"  {r['source']}")
        if t.get("workday_share"):
            w("  workday share (Mon-Fri 08-19 local): " + ", ".join(f"{k.split(' (')[0]} {int(v * 100)}%" for k, v in t["workday_share"].items()))
            if t["clusters"] < 6:
                w("  (fewer than 6 bursts: shown for context, not scored)")
        if t.get("by_field"):
            w("  bursts by source field: " + ", ".join(f"{k} {v}" for k, v in t["by_field"].items()))
        w("")
    if d.get("languages_offered"):
        w(C.w("1", "LANGUAGES OFFERED") + "  " + ", ".join(d["languages_offered"]))
        w("")
    infra_bits = []
    if d.get("server"):
        infra_bits.append(f"server: {d['server']}")
    if d.get("ipinfo"):
        for x in d["ipinfo"]:
            infra_bits.append(f"{x.get('ip')}: {x.get('org')} ({x.get('city')}, {x.get('country')})")
    if d.get("behind_cdn"):
        infra_bits.append(f"behind CDN ({d['behind_cdn']}): origin hidden")
    if d.get("registrar"):
        infra_bits.append(f"registrar: {d['registrar']}, created {d.get('domain_created')}")
    if d.get("sourcemap_usernames"):
        infra_bits.append("usernames in source maps: " + ", ".join(d["sourcemap_usernames"]))
    if d.get("crawled"):
        infra_bits.append(f"also crawled {len(d['crawled'])} pages")
    if d.get("third_party_hosts"):
        infra_bits.append("third-party hosts: " + ", ".join(d["third_party_hosts"][:15]))
    if infra_bits:
        w(C.w("1", "CONTEXT"))
        for b in infra_bits:
            w("  " + b)
        w("")
    w(C.w("2", "Caveats: " + " ".join(rep["caveats"][:1])))


def markdown_report(rep) -> str:
    out = [f"# sitetells report: {rep['target']}", "",
           f"- Final URL: {rep['final_url']}", f"- Fetched: {rep['fetched_at_utc']}",
           f"- html lang: `{rep['page_language'].get('html_lang') or ''}`; presents as {presents_label(rep['page_language']['content_region'], rep['page_language'].get('html_lang') or '')}",
           "", "## Bottom line", ""]
    out += [f"- {ln}" for ln in rep["bottom_line"]]
    if rep["scorecard"]:
        out += ["", "## Scorecard", "", "| Region | Build | Content | Infra | Timing | Support | Level |",
                "|---|---:|---:|---:|---:|---:|---|"]
        for v in rep["scorecard"]:
            out.append(f"| {v['label']} | {v['build']} | {v['content']} | {v['infra']} | {v['timing']} | {v['support']} | {v['level'] or '-'} |")
    for tier, title in TIERS:
        fs = [f for f in rep["findings"] if f["tier"] == tier]
        if not fs:
            continue
        out += ["", f"## {title}", ""]
        for f in fs:
            out += [f"### [{f['weight']}] {f['title']} ({label(f['region'])})", "", f["why"], ""]
            out += [f"- `{e}`" for e in f["evidence"][:8]]
            out.append("")
    t = rep["details"].get("timing") or {}
    if t.get("rows"):
        out += ["## Timing", "", "| UTC | Beijing | Moscow | Tehran | US Eastern | Source |", "|---|---|---|---|---|---|"]
        for r in t["rows"]:
            out.append(f"| {r['utc']} | {r['Beijing (UTC+8)']} | {r['Moscow (UTC+3)']} | {r['Tehran (UTC+3:30)']} | {r['US Eastern']} | {r['source']} |")
    out += ["", "## Caveats", ""] + [f"- {c}" for c in rep["caveats"]]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
ASSET_EXT = re.compile(r"\.(jpg|jpeg|png|gif|webp|svg|ico|css|js|mjs|map|pdf|zip|mp4|mp3|woff2?|ttf|otf|xml|json|txt)$", re.I)


def pick_links(page: Page, n: int) -> list:
    """Same-site links, preferring ones that look like the target (e.g. other /article/ pages)."""
    if not page.soup or not page.host or n <= 0:
        return []
    site = reg_domain(page.host)
    tpath = [x for x in urlparse(page.final_url).path.split("/") if x]
    seen, cands = {page.final_url.split("#")[0]}, []
    for a in page.soup.find_all("a", href=True):
        u = urljoin(page.final_url, a["href"]).split("#")[0]
        p = urlparse(u)
        if p.scheme not in ("http", "https") or reg_domain(p.hostname or "") != site:
            continue
        if ASSET_EXT.search(p.path) or u in seen:
            continue
        seen.add(u)
        segs = [x for x in p.path.split("/") if x]
        sim = sum(1 for a_, b_ in zip(segs, tpath) if a_ == b_) + (1 if len(segs) == len(tpath) else 0)
        cands.append((-sim, len(cands), u))
    return [u for _, _, u in sorted(cands)[:n]]


def analyze(target: str, args) -> dict:
    is_file = bool(args.file)
    fetcher = Fetcher(timeout=args.timeout, ua=args.ua, accept_language=args.accept_language,
                      insecure=args.insecure, allow_remote=not (is_file and not args.fetch_remote))
    fetched_at = dt.datetime.now(dt.timezone.utc)
    info: dict = {}
    wb = getattr(args, "wayback", None)
    if wb and not is_file:
        tgt = target if re.match(r"https?://", target) else "https://" + target
        ts = wayback_lookup(tgt, "" if wb == "latest" else ("19960101" if wb == "earliest" else wb))
        if not ts:
            page = Page(target=target, errors=[f"no Wayback snapshot found for {tgt}"])
            return build_report(target, page, Findings(), [], "en", info, fetched_at, args)
        fetcher.wayback_ts = ts
        info["wayback_snapshot"] = ts
        fetched_at = dt.datetime.strptime(ts[:14].ljust(14, "0"), "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)
        args.no_lookups = True  # today's DNS/hosting says nothing about the archived site
    page = collect(target, fetcher, max_assets=args.max_assets, probe_maps=args.probe_maps, is_file=is_file)
    F = Findings()
    if page.soup is None:
        return build_report(target, page, F, [], "en", info, fetched_at, args)
    if args.render and not is_file:
        page.rendered = render(page.final_url, args.ua, args.timeout)
        if page.rendered.get("html") and not page.rendered.get("warning"):
            # analyse the rendered DOM too (SPAs build their content with JS)
            rsoup = BeautifulSoup(page.rendered["html"], "html.parser")
            if len(visible_text(rsoup)) > len(visible_text(page.soup)):
                page.soup = rsoup
                page.html = page.rendered["html"]
    content_region = analyze_language(page, F, info)
    timing: list = []
    analyze_fonts(page, F, content_region, info)
    analyze_render(page, F, content_region, info)
    analyze_text(page, F, content_region, info)
    analyze_comments(page, F, content_region)
    analyze_data_layer(page, F, content_region, info, timing)
    analyze_sourcemaps(page, F, content_region, info)
    analyze_identifiers(page, F, content_region)
    analyze_infra(page, F, content_region, info)
    if not args.no_lookups and not is_file:
        lookups(page, F, content_region, info, fetcher, args.ipinfo_token)
    collect_epochs(page, timing, fetched_at)

    crawled = []
    for u in pick_links(page, getattr(args, "crawl", 0)):
        sub = collect(u, fetcher, max_assets=args.max_assets, probe_maps=args.probe_maps)
        if sub.soup is None:
            continue
        scratch: dict = {}
        sub_region = analyze_language(sub, Findings(), scratch)
        if sub_region != content_region:
            info.setdefault("crawl_skipped", []).append(f"{u} (page is in {label(sub_region)})")
            continue
        crawled.append(u)
        analyze_fonts(sub, F, content_region, scratch)
        analyze_text(sub, F, content_region, scratch)
        analyze_comments(sub, F, content_region)
        analyze_data_layer(sub, F, content_region, scratch, timing)
        analyze_sourcemaps(sub, F, content_region, scratch)
        analyze_identifiers(sub, F, content_region)
        analyze_infra(sub, F, content_region, scratch)
        collect_epochs(sub, timing, fetched_at)
        page.errors.extend(f"[{clip(u, 40)}] {e}" for e in sub.errors)
    if crawled:
        info["crawled"] = crawled
    analyze_timing(timing, F, content_region, info, fetched_at)
    verdicts = score(F, content_region)
    return build_report(target, page, F, verdicts, content_region, info, fetched_at, args)


def build_parser():
    ap = argparse.ArgumentParser(
        prog="sitetells",
        description="Find the language-environment 'tells' in a website: who built it, who writes "
                    "it, whose infrastructure it runs on, and who it's built for.")
    ap.add_argument("targets", nargs="*", help="URL(s) to analyse")
    ap.add_argument("--file", help="analyse a saved HTML file (and local CSS/JS next to it)")
    ap.add_argument("--fetch-remote", action="store_true", help="with --file, also fetch remote assets")
    ap.add_argument("--crawl", type=int, default=0, metavar="N",
                    help="also analyse up to N same-site pages linked from the target (favours "
                         "pages that look like it, e.g. other /article/ pages); merges findings "
                         "and gives the timing analysis more data")
    ap.add_argument("--wayback", metavar="WHEN",
                    help="analyse an archived copy from the Wayback Machine instead of the live site: "
                         "YYYYMMDD (closest snapshot to that date), 'earliest', or 'latest'. Early "
                         "snapshots often still have template leftovers that were cleaned up later")
    ap.add_argument("--render", action="store_true",
                    help="also load the page in headless Chromium (Playwright) to measure the fonts "
                         "actually used and whether quotes render full-width")
    ap.add_argument("--no-lookups", action="store_true", help="skip DNS, ipinfo.io and RDAP lookups")
    ap.add_argument("--ipinfo-token", default=os.environ.get("IPINFO_TOKEN"), help="ipinfo.io token (optional)")
    ap.add_argument("--probe-maps", action="store_true", help="try <script>.map for first-party JS even if not referenced")
    ap.add_argument("--max-assets", type=int, default=25, help="max CSS / JS files to fetch (default 25 each)")
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--ua", default=DEFAULT_UA, help="User-Agent")
    ap.add_argument("--accept-language", default="en-US,en;q=0.9")
    ap.add_argument("--insecure", action="store_true", help="don't verify TLS certificates")
    ap.add_argument("--json", help="write the full report as JSON to this path")
    ap.add_argument("--md", help="write a Markdown report to this path")
    ap.add_argument("--verbose", "-v", action="store_true", help="print all evidence")
    ap.add_argument("--no-color", action="store_true")
    ap.add_argument("--version", action="version", version=f"sitetells {__version__}")
    return ap


def default_args(**overrides):
    """Argument namespace with defaults, for using sitetells as a library."""
    args = build_parser().parse_args([])
    for k, v in overrides.items():
        setattr(args, k, v)
    return args


def _setup_console():
    # Windows: enable ANSI colours and make sure CJK / Cyrillic evidence prints instead of crashing
    if os.name == "nt":
        os.system("")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _setup_console()
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.no_color:
        C.on = False
    targets = [args.file] if args.file else args.targets
    if not targets:
        ap.error("give a URL or --file")
    reports = []
    for t in targets:
        rep = analyze(t, args)
        reports.append(rep)
        print_report(rep, verbose=args.verbose)
        if len(targets) > 1:
            print("\n" + "=" * 78 + "\n")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(reports[0] if len(reports) == 1 else reports, fh, ensure_ascii=False, indent=2, default=str)
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write("\n\n---\n\n".join(markdown_report(r) for r in reports))
    return 0


if __name__ == "__main__":
    sys.exit(main())
