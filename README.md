# sitetells

Point it at a website and it looks for the little "tells" that show what language environment the people who built and run the site actually work in. That means fonts, code comments, leftover template settings, embedded app data, server headers, third-party services, typing artifacts, and timestamps.

A lot of this is stuff nobody ever looks at. Most people read the page. This reads the plumbing underneath it, where the defaults, leftovers and habits of the people who built it tend to pile up.

If you want the method itself, step by step, with or without the tool, read [GUIDE.md](GUIDE.md).

## The hard part: "supports Chinese users" vs "built by Chinese speakers"

Those two things look similar and mean completely different things. Lots of legit Western sites support Chinese, Russian, or Persian readers. That's just good i18n. What's interesting is a site that presents as one thing while its plumbing says another.

So sitetells doesn't just count Chinese stuff. It sorts every finding into one of five buckets and scores them separately:

| Tier | Question | Examples |
|---|---|---|
| Build environment | Who built it? | Default font stack starts with a CJK font, code comments in Russian, `<html lang="zh-CN">` left on an English page, database categories stored in Chinese, `renderer=webkit` meta tag, pinyin class names, Chinese-only frameworks, source map paths |
| Authoring artifacts | Who wrote the content? | Full-width punctuation like `？` `：` inside English sentences, Cyrillic letters hiding inside English words, inline font styling pasted from a Chinese editor, file names in Chinese |
| Infrastructure | Whose services does it run on? | Baidu/Yandex analytics, Alibaba/Tencent CDN headers, Chinese services in the CSP allowlist, ICP licence numbers, hosting ASN, registrar |
| Timing | When does the work happen? | Upload filenames with epoch timestamps, `createdAt` fields, converted to Beijing / Moscow / Tehran / US working hours |
| Audience support | Who is it built for? | Language switchers, hreflang, `:lang()` fonts, CJK fonts listed as fallbacks, translation tables |

The font stack is a good example of why this matters. These two lines both "include a Chinese font":

```css
/* Supporting Chinese readers. Latin text uses Inter, Chinese characters fall back to PingFang. */
body { font-family: Inter, -apple-system, "PingFang SC", sans-serif; }

/* Chinese template default. ALL text, including English, is drawn with Noto Sans SC. */
:root { --font-body: "Noto Sans SC", -apple-system, sans-serif; }
```

The first one is audience support. The second one is a build environment tell, and it's the one that makes curly quotes render a full em wide on an English page (the "weird spaces"). sitetells knows the difference, including when the stack is hidden behind a CSS variable.

## Install

```bash
git clone https://github.com/ArgeliusLabs/sitetells
cd sitetells
pip install -r requirements.txt

# optional, for --render
pip install playwright
playwright install chromium
```

Python 3.9+.

## Usage

```bash
# basic
python sitetells.py https://example.org

# also look at up to 15 similar pages on the same site (other /article/ pages, etc.)
# merges findings and gives the timing analysis enough data to mean something
python sitetells.py https://example.org/article/123 --crawl 15

# load it in a real headless browser and measure what fonts actually draw the text,
# and whether quotes render full-width
python sitetells.py https://example.org --render

# save reports
python sitetells.py https://example.org --json report.json --md report.md

# analyse an archived copy (dead or seized sites, or the earliest version of a live one)
python sitetells.py https://example.org --wayback earliest
python sitetells.py https://example.org --wayback 20240315

# analyse a saved page (wget / SingleFile / "Save page as")
python sitetells.py --file saved/index.html

# several sites at once
python sitetells.py https://site-one.org https://site-two.org --json all.json
```

| Option | What it does |
|---|---|
| `--crawl N` | Also analyse up to N same-site pages. Pages in a different language than the target are skipped and listed, so a site's Chinese section doesn't get counted against its English section. |
| `--wayback WHEN` | Analyse an archived copy from the Wayback Machine: `YYYYMMDD` (closest snapshot), `earliest`, or `latest`. Dead and seized sites can still be analysed, and early snapshots often still have template leftovers that got cleaned up later. Archived response headers are mapped back, so CSP and server headers still get checked. |
| `--render` | Headless Chromium. Measures the rendered fonts with the DevTools protocol and measures the width of `’` in the page's real font. Needs Playwright. |
| `--no-lookups` | Skip DNS, ipinfo.io and RDAP. Use this when you don't want any requests going anywhere except the target. |
| `--accept-language` | Default `en-US,en;q=0.9`. Some sites serve different content by language, so try `zh-CN` too. |
| `--probe-maps` | Try `script.js.map` for first-party JS even when the map isn't referenced. Source maps leak original code, comments, and sometimes usernames from file paths. |
| `--ipinfo-token` | Optional ipinfo.io token (or set `IPINFO_TOKEN`). |
| `--insecure` | Don't verify TLS. Sketchy sites have sketchy certs. |
| `--verbose` | Print all the evidence, not just the first three lines per finding. |

## What the output looks like

This is from one of the test fixtures, a made-up English-language local news site:

```
BOTTOM LINE
  MISMATCH: the site presents in English but its build environment points to Simplified Chinese (mainland China / PRC), Traditional Chinese (Taiwan / Hong Kong).
  Chinese-language build environment overall: STRONG (build 22, content 0).
  Audience support only (no sign it was built there): Japanese; Korean.

BUILD ENVIRONMENT (WHO BUILT IT)
  [ 8] The site's default font starts with a Simplified Chinese (mainland China / PRC) font (Noto Sans SC)
       - :root (--app-font) → Noto Sans SC, -apple-system, BlinkMacSystemFont, sans-serif
  [ 8] The site's own data stores system values in Simplified Chinese (mainland China / PRC) (1 fields)
       - "name": "本地新闻"
  [ 6] Data uses Traditional Chinese (Taiwan / Hong Kong) strings as lookup keys (1)
       - "生活與娛樂": {…}

INFRASTRUCTURE (WHOSE SERVICES IT RUNS ON)
  [ 3] CSP allowlists Tencent / QQ service
       - frame-src: v.qq.com

TIMING
  UTC                   Beijing      Moscow      Tehran  US Eastern  source
  2025-03-12 06:15    Wed 14:15   Wed 09:15   Wed 09:45   Wed 02:15  createdAt 2025-03-12T06:15:22.410Z
```

Every finding prints a plain-English explanation of what it means and why it matters, so the report is usable by someone who doesn't know what a font stack is.

## How well does it work?

It's been calibrated against 300+ influence-operation domains that governments, research labs and platforms have publicly attributed (Citizen Lab, US DOJ, VIGINUM, OpenAI, Recorded Future), plus openly state-run outlets and two control groups. The full method, sources and results are in [CALIBRATION.md](CALIBRATION.md).

The short version: it's precise, not sensitive.

- Zero false positives on 25 control sites, including heavily multilingual ones like VOA, RFA, the UN, the WHO and Euronews.
- It found the build environment on 9 of 14 openly state-run outlets (Global Times, Xinhua, China Daily, TASS, Sputnik...), mostly from developer comments and debug messages left in their code.
- On 226 analysable covert sites it detected 2, both hand-built CopyCop sites posing as US local news with Russian comments in their CSS. It missed the rest. PAPERWALL, Storm-2035 and Doppelganger run on commercial WordPress themes, page builders or cloned pages, so there's no hand-written code with the builders' language in it.

So a STRONG or MODERATE result is worth taking seriously, and a clean result doesn't mean a site is clean. Custom-built sites leak a lot more than ones built on commercial themes.

## Reading the scores

Each finding has a weight from 1 to 10. Weights are summed per region and per tier.

- STRONG means build environment evidence of 12 or more, or 8 or more backed up by authoring or timing evidence.
- MODERATE means 6 or more build, or a smaller build score backed up by authoring artifacts.
- WEAK means something is there but I wouldn't hang anything on it.
- MISMATCH shows up when a site presents in one language and has MODERATE or STRONG build evidence for another.

Infrastructure and audience support are reported but deliberately don't drive the build verdict. Lots of people use Cloudflare, Google Fonts, and Alibaba Cloud, and lots of good sites support Chinese readers.

## What it checks

Fonts
- Every `font-family`, `font` shorthand, and CSS custom property (`--font-body` and friends), with the selector it applies to
- Whether a regional font comes first in the global default, first in a component, scoped to a language, or just a fallback
- Font names written in Chinese/Japanese characters (`微软雅黑`, including CSS-escaped ones like `\5FAE\8F6F\96C5\9ED1`)
- Self-hosted `@font-face` CJK fonts, Google Fonts families, Next.js hashed font names
- Inline `style="font-family:..."` on content (pasted from an editor)
- With `--render`: which fonts actually drew the glyphs, and the measured width of a curly apostrophe

Language declarations
- `<html lang>` vs the language of the visible text (an English page with `lang="zh-CN"` is a classic template leftover)
- `og:locale`, `Content-Language`, hreflang, legacy charsets (GBK, Big5, windows-1251, KOI8-R)
- Language switcher contents and order

Code and data
- HTML, CSS and JS comments in another script
- Embedded app state (Next.js `__next_f`, `__NEXT_DATA__`, Nuxt, JSON blobs): system values like categories, types and statuses stored in another language, non-English lookup keys, translation tables
- Default/fallback locale settings, hard-coded time zones (`Asia/Shanghai`, `Europe/Moscow`), console/alert/error messages
- Source maps: original file paths, original source comments, usernames in paths
- Pinyin and transliterated-Russian class names and URL paths (`shouye`, `denglu`, `glavnaya`, `novosti`)

Authoring
- Full-width punctuation inside English text (Chinese/Japanese IME left on)
- Mixed Latin + Cyrillic/Greek words (Russian keyboard or deliberate homoglyph evasion)
- `№`, guillemets, CJK date formats, non-Latin alt text / metadata / file names

Infrastructure
- 200+ region-specific third-party hosts (analytics, CDNs, captchas, maps, chat widgets, video embeds, npm mirrors)
- Content-Security-Policy allowlists (a site can be configured for Chinese services even when the current page loads none)
- Response headers from Chinese and Russian clouds/CDNs, Russian DDoS protection, Iranian CDNs
- Chinese-only CMSs and frameworks (DedeCMS, Discuz, ThinkPHP, Layui, uni-app...), Russian ones (1C-Bitrix, Tilda, DLE, uCoz)
- Search engine verification and browser-hint meta tags (Baidu, 360, Sogou, Yandex, `renderer=webkit`, `x5-*`)
- ICP licence and Public Security Bureau filing numbers, Russian INN/OGRN
- IP to ASN/country (ipinfo.io), with CDN detection; registrar and creation date (RDAP)

Timing
- 10- and 13-digit epoch timestamps in URLs and file names, ISO timestamps in page data (labelled by field, like `createdAt`)
- Stamps generated at request time (cache busters) are thrown out
- Close-together stamps are merged into "activity bursts" so one upload doesn't count five times
- Workday share per time zone; only scored with 6+ bursts, and only when one zone fits and US/UK zones don't

## Caveats (read these)

- These are tells about the people and tools behind a site, not proof of who controls it. A Chinese web dev shop, a template bought on a marketplace, and a state-run influence operation can all produce identical artifacts. Corroborate before you attribute anything.
- Audience support is normal. A site offering Chinese, Korean and Spanish isn't suspicious. What's interesting is which languages a site offers, and that's reported so you can read it.
- Behind Cloudflare and similar CDNs, hosting lookups only see the CDN.
- Sites can serve different content by Accept-Language, geography, or login state.
- Timing evidence is easy to fake and easy to misread (schedulers, night shifts, users in other zones). Treat it as supporting evidence only.
- `--render` runs real JavaScript from the target in headless Chromium. Use a VM or an isolated box for anything you don't trust, same as you would for any other browsing.

## Adding signatures

Everything the tool "knows" lives in `signatures.py`: fonts, hosts, headers, frameworks, meta tags, registration markers, time zones, pinyin and transliteration word lists, registrars, ASNs. Adding a line there is the easiest way to make the tool smarter. Pull requests welcome, especially for regions and services I haven't covered well yet.

## Calibration

```bash
python calibration/calibrate.py               # live sites, archived copies for dead ones
python calibration/calibrate.py --mode live
python calibration/calibrate.py --campaign PAPERWALL
```

See [CALIBRATION.md](CALIBRATION.md). If you know of other publicly attributed sites, add them to `calibration/domains.csv` with the source.

## Tests

```bash
pip install pytest
python -m pytest -q tests
```

The fixtures cover a made-up English-language local news site with a Chinese build environment, a legit multilingual site that properly supports Chinese and Japanese readers, a Russian-built site, a clean US site, and a native Chinese site that shouldn't get flagged at all.

## Using it as a library

```python
import sitetells
args = sitetells.default_args(no_lookups=True, crawl=5)
report = sitetells.analyze("https://example.org", args)
print(report["bottom_line"])
```

## License

MIT
