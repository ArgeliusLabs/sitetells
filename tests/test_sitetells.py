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


# ---------------------------------------------------------------------------
# Regression tests from calibration (each one was a real false positive or miss)
# ---------------------------------------------------------------------------
def _page(tmp_path, html, css=None):
    d = tmp_path / "s"
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(html, encoding="utf-8")
    if css is not None:
        (d / "style.css").write_text(css, encoding="utf-8")
    args = st.default_args(file=str(d / "index.html"), no_lookups=True)
    return st.analyze(args.file, args)


ENGLISH_BODY = "<p>" + "Plain English text about the city council and the weather this week. " * 5 + "</p>"


def test_secondary_font_variable_is_not_a_global_default(tmp_path):
    # Euronews-style: an Arabic font in --font-family-secondary on :root, body uses another var
    rep = _page(tmp_path, f"<html lang='en'><head><link rel=stylesheet href=style.css></head><body>{ENGLISH_BODY}</body></html>",
                ":root{--font-family-default: Inter, sans-serif; --font-family-secondary: 'Noto Naskh Arabic', var(--font-family-default)}"
                "body{font-family: var(--font-family-default)}")
    assert "font-default-first" not in keys(rep)


def test_russian_foundry_font_is_weak(tmp_path):
    # Newspack themes default to PT Serif (ParaType), free on Google Fonts
    rep = _page(tmp_path, f"<html lang='en'><head><link rel=stylesheet href=style.css></head><body>{ENGLISH_BODY}</body></html>",
                ":root{--newspack-theme-font-body: 'PT Serif', Georgia, serif} body{font-family: var(--newspack-theme-font-body)}")
    assert all(v["level"] in (None, "WEAK") for v in rep["scorecard"])


def test_soundcloud_is_not_dcloud(tmp_path):
    rep = _page(tmp_path, f"<html lang='en'><body><div class='widget--soundcloud'></div>{ENGLISH_BODY}</body></html>")
    assert not any("uni-app" in f["title"] for f in rep["findings"])


def test_single_comment_is_not_strong(tmp_path):
    rep = _page(tmp_path, f"<html lang='en'><body><!-- виджет --> {ENGLISH_BODY}</body></html>")
    f = [x for x in rep["findings"] if x["key"] == "comments"]
    assert f and f[0]["weight"] <= 4


def test_regex_literal_in_minified_js_is_not_a_comment():
    code = 'a.regex(/^\\/[^\\s]*$/,"Absolute paths must start with /"),b={ru:"Привет мир"}'
    assert not any(st.region_for_text(c) for c in st.js_comments(code))


def test_single_mixed_script_word_is_weak(tmp_path):
    rep = _page(tmp_path, f"<html lang='en'><body><a>Pусский</a>{ENGLISH_BODY}</body></html>")
    f = [x for x in rep["findings"] if x["key"] == "mixed-script"]
    assert f and f[0]["weight"] <= 2


def test_simplified_chinese_inside_japanese(tmp_path):
    rep = _page(tmp_path, "<html lang='ja'><head><title>东京ビルダーズ</title></head><body>"
                "<p>政治、経済、社会、国际、スポーツ、カルチャーのニュースをお届けします。东京の最新情報と日报。</p></body></html>")
    f = [x for x in rep["findings"] if x["key"] == "simplified-in-ja"]
    assert f and f[0]["region"] == "zh-Hans"


def test_japanese_shared_forms_do_not_trigger(tmp_path):
    # 国 会 学 体 are standard Japanese too
    rep = _page(tmp_path, "<html lang='ja'><body><p>国会で学生の体力について議論されました。東京のニュースです。</p></body></html>")
    assert "simplified-in-ja" not in keys(rep)


def test_rtl_rules_are_language_scoped():
    assert st.selector_scope("html[dir=rtl] body") == "lang"
    assert st.selector_scope(".rtl .title") == "lang"


def test_wayback_header_mapping(monkeypatch):
    f = st.Fetcher()
    f.wayback_ts = "20240101000000"

    def fake(url):
        r = st.Resp(url, status=200, content=b"<html></html>")
        r.headers = {"content-type": "text/html", "server": "ia", "x-archive-orig-server": "Tengine",
                     "x-archive-orig-content-security-policy": "frame-src v.qq.com"}
        assert url.startswith("https://web.archive.org/web/20240101000000id_/")
        return r
    monkeypatch.setattr(f, "_get_remote", fake)
    r = f.get("https://example.org/")
    assert r.url == "https://example.org/"
    assert r.headers["server"] == "Tengine"
    assert "content-security-policy" in r.headers


def test_presents_label():
    assert st.presents_label("en", "fr-FR") == "French"
    assert st.presents_label("en", "") == "English"
    assert st.presents_label("ja", "ja") == "Japanese"


def test_popular_latin_capable_regional_fonts_are_weak(tmp_path):
    # Heebo (Hebrew) and Cairo (Arabic) are also widely used Latin fonts on Google Fonts
    rep = _page(tmp_path, f"<html lang='en'><head><style>body{{font-family: Heebo, sans-serif}} h1{{font-family: Cairo, sans-serif}}</style></head><body>{ENGLISH_BODY}</body></html>")
    assert "font-default-first" not in keys(rep)
    assert all(v["level"] in (None, "WEAK") for v in rep["scorecard"])


def test_japanese_dates_are_not_a_chinese_tell(tmp_path):
    rep = _page(tmp_path, "<html lang='ja'><body><p>2024年3月12日、東京で会議が開かれました。ニュースをお届けします。</p></body></html>")
    assert not any("date format" in f["title"] for f in rep["findings"])


def test_theme_code_comments_are_ignored(tmp_path):
    # Storm-2035's niothinker.com: Russian comments inside a commercial WordPress theme's JS
    d = tmp_path / "s"
    (d / "wp-content" / "themes" / "popito" / "js").mkdir(parents=True)
    (d / "wp-content" / "themes" / "popito" / "js" / "custom.js").write_text(
        "// остановить действие функции\n// если достигнуто максимальное значение\nvar a=1;", encoding="utf-8")
    (d / "index.html").write_text(
        f"<html lang='en'><head><script src='wp-content/themes/popito/js/custom.js'></script></head><body>{ENGLISH_BODY}</body></html>",
        encoding="utf-8")
    args = st.default_args(file=str(d / "index.html"), no_lookups=True)
    rep = st.analyze(args.file, args)
    assert "comments" not in keys(rep)


def test_wayback_retries_on_429(monkeypatch):
    f = st.Fetcher()
    calls = []

    def once(url, connect_timeout=None, read_timeout=None):
        calls.append(url)
        r = st.Resp(url, status=429 if len(calls) < 3 else 200, content=b"ok")
        r.headers = {"retry-after": "0"}
        return r
    monkeypatch.setattr(f, "_get_once", once)
    monkeypatch.setattr(st._time, "sleep", lambda s: None)
    monkeypatch.setattr(st, "WAYBACK_MIN_GAP", 0)
    r = f._get_remote("https://web.archive.org/web/2024id_/https://example.org/")
    assert r.status == 200 and len(calls) == 3


def test_non_archive_requests_are_not_retried(monkeypatch):
    f = st.Fetcher()
    calls = []
    monkeypatch.setattr(f, "_get_once", lambda url, **kw: calls.append(url) or st.Resp(url, status=429))
    f._get_remote("https://example.org/")
    assert len(calls) == 1


# from the full archived calibration run
def _fw_hits(text):
    import signatures as S
    import re
    return [note for rx, reg, w, tier, note in S.FRAMEWORKS if re.search(rx, text, re.I)]


def test_framework_patterns_ignore_random_strings():
    assert _fw_hits("var k=['kP','ib5RW6W','cSkcAmob','jLNdUCoz','WOOOaCkf']") == []          # AP News
    assert _fw_hits('<div class="HomepageMiddle_root__RS160"><div class="x">') == []          # The Atlantic
    assert _fw_hits("n1.ntv.com.tr/gorsel/BeZ_qg5lMUCOzAOvkE034w.jpg?width=1080") == []       # PAPERWALL


def test_framework_patterns_still_match_the_real_thing():
    assert any("uCoz" in n for n in _fw_hits('<script src="//s1.ucoz.net/src/u.js"></script>'))
    assert any("DataLife" in n for n in _fw_hits("<script>var dle_root = '/';</script>"))
    assert any("Bitrix" in n for n in _fw_hits('<link href="/bitrix/templates/main/style.css">'))


def test_guillemets_only_count_on_english_pages(tmp_path):
    rep = _page(tmp_path, "<html lang='fr'><body><p>Le ministre a parlé de « souveraineté » et de « sécurité » hier soir à Paris.</p></body></html>")
    assert "guillemets" not in keys(rep)


def test_native_font_name_as_fallback_is_weak(tmp_path):
    # spiegel.agency (Doppelganger clone): Japanese font names deep in a cloned fallback stack
    rep = _page(tmp_path, f"<html lang='en'><head><style>.x{{font-family: Helvetica, Arial, メイリオ, meiryo, sans-serif}}</style></head><body>{ENGLISH_BODY}</body></html>")
    f = [x for x in rep["findings"] if x["key"] == "font-native-name"]
    assert f and f[0]["weight"] <= 3
