import os
import sys
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import sitetells as st  # noqa: E402

FIX = os.path.join(HERE, "fixtures")


def run_file(name, **kw):
    args = st.default_args(file=os.path.join(FIX, name, "index.html"), no_lookups=True, **kw)
    return st.analyze(args.file, args)


def level(rep, region):
    for v in rep["scorecard"]:
        if v["region"] == region:
            return v["level"]
    return None


def keys(rep):
    return {f["key"] for f in rep["findings"]}


def test_mismatch_site_is_chinese_build():
    rep = run_file("mismatch_site")
    assert rep["page_language"]["content_region"] == "en"
    assert level(rep, "zh-Hans") == "STRONG"
    assert rep["bottom_line"][0].startswith("MISMATCH")
    k = keys(rep)
    assert "font-default-first" in k
    assert "data-canonical" in k
    assert "csp-host" in k
    rows = rep["details"]["timing"]["rows"]
    assert rows and rows[0]["Beijing (UTC+8)"] == "Wed 14:15"


def test_i18n_site_is_support_only():
    rep = run_file("i18n_ok")
    assert all(v["level"] is None for v in rep["scorecard"])
    assert not any(l.startswith("MISMATCH") for l in rep["bottom_line"])
    assert any("Audience support only" in l for l in rep["bottom_line"])


def test_russian_build():
    rep = run_file("ru_built")
    assert level(rep, "ru") == "STRONG"
    k = keys(rep)
    for want in ("comments", "charset", "mixed-script", "translit", "code-locale-default"):
        assert want in k, want


def test_clean_site_has_no_findings():
    rep = run_file("clean_us")
    assert rep["findings"] == []
    assert rep["bottom_line"][0].startswith("Nothing points away")


def test_native_chinese_site_not_flagged_as_mismatch():
    rep = run_file("zh_native")
    assert rep["page_language"]["content_region"] == "zh-Hans"
    assert not any(l.startswith("MISMATCH") for l in rep["bottom_line"])
    assert any(f["key"].startswith("marker:") and f["tier"] == "infra" for f in rep["findings"])


def test_fullwidth_punctuation_and_lang_attr(tmp_path):
    d = tmp_path / "s"
    d.mkdir()
    (d / "index.html").write_text(
        '<html lang="zh-CN"><head><meta charset="utf-8"></head><body>'
        "<p>Fix the road（now）， the council must listen： it is our money.</p>"
        "<p>Neighbors deserve better than this, and they know it.</p></body></html>",
        encoding="utf-8")
    args = st.default_args(file=str(d / "index.html"), no_lookups=True)
    rep = st.analyze(args.file, args)
    k = keys(rep)
    assert "fullwidth-punct" in k
    assert "lang-attr-mismatch" in k


def test_script_helpers():
    assert st.han_variant("本地新闻") == "zh-Hans"
    assert st.han_variant("生活與娛樂") == "zh-Hant"
    assert st.cyrillic_variant("Привіт") == "uk"
    assert st.cyrillic_variant("Привет") == "ru"
    assert st.arabic_variant("سلام چطوری") == "fa"
    assert st.region_for_text("日本語のテキスト") == "ja"
    assert st.selector_scope(":root") == "global"
    assert st.selector_scope("html[lang='ja']") == "lang"
    assert st.selector_scope(".card h2") == "component"
    assert st.normalize_family("__Noto_Sans_SC_5a1b2c") == "Noto Sans SC"


def test_font_shorthand_and_escaped_names(tmp_path):
    d = tmp_path / "s"
    d.mkdir()
    (d / "index.html").write_text(
        "<html lang='en'><head><style>body{font:14px/1.5 \\5FAE\\8F6F\\96C5\\9ED1, Arial, sans-serif}"
        "</style></head><body><p>Hello there, this is a plain English page.</p></body></html>",
        encoding="utf-8")
    args = st.default_args(file=str(d / "index.html"), no_lookups=True)
    rep = st.analyze(args.file, args)
    k = keys(rep)
    assert "font-native-name" in k      # 微软雅黑 decoded from CSS escapes
    assert "font-default-first" in k


class _HeaderHandler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=os.path.join(FIX, "clean_us"), **kw)

    def end_headers(self):
        self.send_header("Server", "Tengine")
        self.send_header("EagleId", "abc123")
        super().end_headers()

    def log_message(self, *a):
        pass


def test_headers_over_http():
    srv = HTTPServer(("127.0.0.1", 0), _HeaderHandler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        url = f"http://127.0.0.1:{srv.server_port}/index.html"
        args = st.default_args(no_lookups=True)
        rep = st.analyze(url, args)
        titles = " ".join(f["title"] for f in rep["findings"])
        assert "Tengine" in titles
        assert "Alibaba Cloud CDN" in titles
    finally:
        srv.shutdown()


def test_request_time_stamps_ignored():
    import datetime as dt
    F = st.Findings()
    info = {}
    now = dt.datetime.now(dt.timezone.utc)
    st.analyze_timing([(now, "cache buster"), (now - dt.timedelta(days=3), "upload")], F, "en", info, now)
    assert info["timing"]["dropped_request_time"] == 1
    assert info["timing"]["events"] == 1


def _have_chromium():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:
        return False


@pytest.mark.skipif(not _have_chromium(), reason="playwright/chromium not available")
def test_render_measures_fullwidth_quotes():
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=FIX, **kw)

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{srv.server_port}/mismatch_site/index.html"
        rep = st.analyze(url, st.default_args(no_lookups=True, render=True, timeout=15))
        q = rep["details"].get("quote_check")
        if not q or not q["checked"]:
            pytest.skip("no CJK font available to the headless browser")
        assert q["full_width"] >= 1
    finally:
        srv.shutdown()
