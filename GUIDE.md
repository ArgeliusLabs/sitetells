# Reading a website for language-environment tells

A step-by-step guide to working out what language environment the people behind a website work in, by hand and with sitetells.

## What we're actually looking for

Every website is built by people, and people leave habits behind. A developer who thinks in Russian writes their CSS notes in Russian. A team working on Chinese tooling ends up with a Chinese font as the default. Someone typing English with a Chinese input method still switched on produces full-width punctuation like `？` and `：`. None of it is visible if you just read the page, and almost none of it is deliberate. That's what makes it useful.

The whole method comes down to keeping four questions separate, because they get mashed together constantly:

| Question | What it looks like | Does it tell you who built it? |
|---|---|---|
| Who is it built for? | Language switchers, translations, fonts that kick in only for Chinese text | No. Supporting Chinese readers is normal. |
| Whose services does it use? | Chinese CDNs, Russian analytics, Iranian hosting | Sometimes. It's a choice somebody made, but anyone can sign up for anything. |
| Who wrote the content? | Full-width punctuation, Cyrillic letters inside English words, Simplified Chinese characters in Japanese text | Yes, about the author of that text. |
| Who built the site? | Default fonts, code comments, debug messages, data stored in another language, template leftovers | Yes, about the builder. |

The interesting finding is never "this site has Chinese in it." Plenty of good sites do. The interesting finding is a mismatch: a site that presents as one thing while its plumbing says another. An "American local news" site whose developers left notes in Russian in the stylesheet. An English-language campaign site whose database stores its categories in Simplified Chinese.

And one thing up front, because it matters more than anything else in this guide: these are tells about the environment, not attribution. A Chinese web agency, a template bought on a marketplace and a state-run operation can all leave identical artifacts. Your report should say "built in a Chinese-language environment," not "run by China," unless you've got a lot more than this.

## Before you start

- Look from a VM or an isolated browser profile, especially if you're going to load the page with scripts running.
- Don't sign up, sign in, or interact. Reading is enough.
- Capture first. Save the page to the Wayback Machine (web.archive.org/save), take screenshots, and save the HTML. Sites get cleaned up or taken down, sometimes right after someone starts asking questions.
- Write down the time and your browser's language settings. Some sites serve different content by language, location or login state.

## Step 1. Read it like a reader, but squint

Start with the page itself and look for things that feel slightly off.

- Weird spacing around apostrophes and quotes (`children’ s`, `‘ honor ’`). That's often a Chinese or Japanese font drawing the curly quotes full-width. Step 3 explains why.
- Full-width punctuation in English: `？` `！` `：` `（` `）` `，`. Those come from a Chinese or Japanese input method left switched on. Native English typists don't produce them.
- Guillemets « » or the numero sign № in English text. Normal in Russian (and French). Weak on its own.
- Simplified Chinese characters on a Japanese-language page: 东京 where Japanese writes 東京, 日报 for 日報, 国际 for 国際. PAPERWALL's Japanese sites did exactly this.
- Dates like 2024年3月12日 on an English page.
- The English itself: odd word choices, sentence structures that read like translation. Treat this as a hunch, not evidence.

Write down what you see. It tells you where to dig in the next steps.

## Step 2. Check what the page says it is

Right-click > View Page Source, and look near the top.

- `<html lang="...">`: an English page with `lang="zh-CN"` or `lang="ru"` is almost always a template default nobody changed. That points at the template's home language and usually the developer's.
- `<meta charset="...">`: GBK, GB2312 and Big5 are old Chinese encodings, and windows-1251 and KOI8-R are old Russian ones. A modern site built elsewhere would be UTF-8.
- `og:locale` and other locale metadata that don't match the page.
- `<meta name="renderer" content="webkit">`: tells Chinese dual-engine browsers (360, QQ, Sogou) to use WebKit. It's a near-universal line in Chinese templates, and it means nothing to anyone outside that market. Same for the `x5-*` tags (QQ and WeChat browsers).
- Search-engine verification tags for Baidu, 360, Sogou or Yandex, and ICP licence numbers like 京ICP备12345678号 in the footer. ICP numbers mean the site is registered with China's MIIT, about as close to a smoking gun as public web data gets.

## Step 3. Fonts

This is the one that catches people out, so it's worth understanding properly.

A font stack is a list of fonts in priority order. The browser draws each character with the first font in the list that has it. Compare these two:

```css
/* Supporting Chinese readers. Latin text uses Inter; Chinese characters fall back to PingFang. */
body { font-family: Inter, -apple-system, "PingFang SC", sans-serif; }

/* Chinese template default. ALL text, including English, is drawn with Noto Sans SC. */
:root { --font-body: "Noto Sans SC", -apple-system, sans-serif; }
body  { font-family: var(--font-body); }
```

The first one is good multilingual design. The second puts a Chinese font in charge of the English text. That's what a developer working in Chinese ends up with by default, and nobody building for English readers would choose it. It's also the cause of the weird quote spacing from Step 1: CJK fonts draw curly quotes a full character wide.

How to check by hand in Chrome:

1. Right-click a paragraph of the main English text > Inspect.
2. In the Styles pane, find `font-family` and see what's first. If it says `var(--something)`, look for where that variable is defined, usually on `:root` or `html`.
3. Switch to the Computed tab and scroll to the bottom. "Rendered Fonts" shows the font that actually drew the text, and how many glyphs.

In Firefox, the Fonts panel in the Inspector does the same thing.

What counts and what doesn't:

| Situation | Means |
|---|---|
| Chinese/Japanese/Arabic/Thai font first in the global default (`:root`, `html`, `body`) | Strong build tell |
| Same, but only on one component | Medium; a component might exist to show that language |
| Regional font after a Latin font | Support. Normal. |
| Regional font inside `:lang(zh)`, `[lang=ja]` or `[dir=rtl]` rules | Proper i18n. Not a tell. |
| Font name written in its own script (`微软雅黑`, `メイリオ`) and first in the stack | Strong; developers outside that language use the English name |
| Font from a Russian or Vietnamese foundry, or a popular Latin font with a regional origin (PT Serif, Heebo, Cairo, Kanit) | Weak. Lots of Western designers use these. PT Serif is the default font in a major US news theme. |

## Step 4. View source and read the leftovers

Developers write comments and debug messages in the language they think in, and they forget to remove them.

In Chrome DevTools, press Ctrl+Shift+F (Cmd+Option+F on a Mac) to search across every file the page loaded. Turn on the regex option (`.*`) and search for:

```
[一-鿿]        Chinese characters (also kanji)
[぀-ヿ]        Japanese kana
[가-힯]        Korean
[Ѐ-ӿ]        Cyrillic
[؀-ۿ]        Arabic script (Persian, Arabic, Urdu)
```

Then look at where each hit is:

- HTML comments (`<!-- 网站头部 -->`, site header) and CSS comments (`/* Основной стиль для меню */`, main style for the menu) in the site's own files. Strong.
- `console.log('播放结束')`, `alert(...)`, error messages. These are written for the developer, in the developer's language. Strong.
- Class names and URL paths in pinyin (`shouye` home, `denglu` login, `xinwen` news) or transliterated Russian (`glavnaya`, `novosti`, `kontakty`). Medium.
- Alt text, title attributes, meta keywords, uploaded file names in another language. Medium. Nobody reads these on screen, so they get left in the author's language.

And check who wrote the file before you get excited:

- Anything under `wp-content/plugins/`, `wp-content/themes/`, `node_modules`, `vendor` or a library file was written by someone else. A Russian comment inside a commercial WordPress theme tells you about the theme author, not the site operator. That exact thing made an Iranian site look Russian during calibration.
- One comment is thin. An embedded widget or a pasted snippet can carry one. Several, in the site's own files, is a pattern.
- Minified JavaScript is full of regex and random strings. Make sure what you found is actually a comment.

## Step 5. The data layer

Modern sites ship their data to the browser along with the page, and that data often reveals what language the system was built in, even when every word on screen is English.

Where to look in the page source:

- Next.js: `self.__next_f.push(...)` blocks or `<script id="__NEXT_DATA__">`
- Nuxt: `window.__NUXT__`
- Anything else: `<script type="application/json">`, `window.__INITIAL_STATE__`, big JSON blobs

What matters is which fields hold the other language:

| In the data | Means |
|---|---|
| System values (categories, types, statuses, tags, error messages) in Chinese while the page shows English | Strong. The database's native language is Chinese and English is a translation layer on top. |
| Lookup keys in another language (`"政治與社會": {"en": "Politics and Society", ...}`) | Strong. The code looks things up by the non-English name. |
| Translation tables keyed by locale (`"zh": "...", "ru": "..."`) | Support. Ordinary i18n. |
| Titles or body text of individual posts in another language | Content. The site hosts that content. It tells you who they're aiming at, not who built it. |
| `defaultLocale: "zh-CN"` or `fallbackLng: "ru"` in config | Strong-ish. The developer's working language leaking into config. |

Sometimes the data also shows you things that have nothing to do with language but are worth having: engagement counts that don't add up, admin usernames, creation timestamps.

## Step 6. Infrastructure

Open DevTools > Network, reload, and look at the domains the page talks to. Then look at the response headers on the main page.

- Region-specific services: Baidu Tongji, CNZZ, Yandex.Metrika, Chinese npm mirrors and CDNs (BootCDN, Staticfile), Alibaba/Tencent cloud storage, Geetest captchas, WeChat SDKs, ArvanCloud (Iran).
- Response headers: `Server: Tengine` (Alibaba), `EagleId` (Alibaba CDN), `X-NWS-LOG-UUID` (Tencent), `Server: ddos-guard` (Russian-origin), `ar-*` headers (ArvanCloud).
- The `Content-Security-Policy` header lists the outside services the site is allowed to use, written by whoever runs it. A Chinese video platform in the allowlist of a site presenting as US local news is a deliberate choice, even if nothing on the current page uses it.
- DNS, hosting ASN and registrar. Behind Cloudflare you'll only see Cloudflare. Hong Kong hosting is popular with mainland operators because it needs no ICP licence.

Two cautions. Infrastructure is a choice anyone can make, so it backs up build tells but rarely stands alone. And images hotlinked from a Russian news site usually just mean the articles were copied from there. That points at the content source, not the operator. PAPERWALL's Chinese-run sites were full of images from a Russian news aggregator.

## Step 7. Timing

Timestamps leak when the work happens.

- Upload file names with epoch timestamps: `cover_1741760122410.jpg` is milliseconds since 1970. In the DevTools console, `new Date(1741760122410).toISOString()` converts it.
- `createdAt`, `datePublished`, `dateModified` in the page data or structured data.
- `?ver=1721202997` cache busters on WordPress and Elementor files are often the time a file was regenerated.

Convert them to Beijing (UTC+8), Moscow (UTC+3), Tehran (UTC+3:30) and US time, and see where they land. Then be careful:

- Throw out anything generated at the moment you loaded the page.
- Several stamps within a few minutes are one burst of activity, not several.
- You need a lot of bursts before a pattern means anything. Schedulers, night shifts and users in other time zones all muddy it.
- Timezone offsets in timestamps (`+08:00`) say where the server or app clock is set. UTC+8 also covers Singapore, Malaysia, the Philippines, Hong Kong, Taiwan and Western Australia.

## Step 8. History

The live site is the cleaned-up version. The first few snapshots in the Wayback Machine are where the template leftovers usually still exist: a `lang="zh-CN"` that got fixed later, placeholder text, a default theme. Certificate transparency logs (crt.sh) show when the site got its first certificate and turn up subdomains like `staging.` or `admin.` that nobody thought to lock down.

Domain registration (RDAP or WHOIS) gives you a creation date. A domain registered a few weeks before a "grassroots" campaign launched is worth a line in your notes.

## Step 9. Look across sites

The biggest operations don't leak much per site. They use commercial themes, page builders, cloned pages and clean apps, so there's no hand-written code to give them away. Their tells show up when you compare sites:

- The same theme, plugin set, font variables, CSP text or analytics IDs across a group of "unrelated" outlets.
- The same maintenance happening at the same time. The archived snapshots of three Storm-2035 sites (teorator.com, evenpolitics.com and niothinker.com) show Elementor Pro files regenerated within 10 minutes of each other on Wednesday 17 July 2024, between 11:16 and 11:25 Tehran time. Somebody updated all three in one sitting.
- The same content source (one newswire, one aggregator) feeding dozens of local-looking sites.

If one site gives you something strong, that's your pivot. Search urlscan, PublicWWW, Shodan or Censys for the distinctive bits and see what else shares them.

## Doing it with sitetells

sitetells runs Steps 2 to 7 automatically and keeps the four questions separate in its scoring.

```bash
# one site
python sitetells.py https://example.org

# also look at up to 15 similar pages on the same site (gives timing more to work with)
python sitetells.py https://example.org/article/123 --crawl 15

# load it in a real browser and measure the rendered fonts and quote widths
python sitetells.py https://example.org --render

# a dead or seized site, or the earliest archived version of a live one
python sitetells.py https://example.org --wayback earliest
python sitetells.py https://example.org --wayback 20240315

# save reports for your case file
python sitetells.py https://example.org --json report.json --md report.md
```

Reading the report:

- BOTTOM LINE is the summary. MISMATCH means the site presents in one language and has MODERATE or STRONG build evidence for another.
- SCORECARD shows the weight of evidence per region, split into build, content, infrastructure, timing and support. Only build and content drive the verdict.
- Each finding has a weight (1 to 10), a plain-English explanation of why it matters, and the actual evidence. Always read the evidence. The tool is pattern matching, and you're the analyst.

## How much to trust a result

sitetells was calibrated against 300+ sites that governments, research labs and platforms have publicly attributed, plus openly state-run media and control sites (details in CALIBRATION.md).

- Zero false positives on 25 control sites, including heavily multilingual ones (VOA, RFA, RFE/RL, the UN, the WHO, Euronews).
- It found the environment on 9 of 14 openly state-run outlets, mostly from developer comments and debug messages.
- On 226 covert sites it detected 2, both hand-built CopyCop sites with Russian comments in their CSS. It missed the rest, which were built on commercial themes, page builders or cloned pages.

So:

- STRONG or MODERATE is worth taking seriously.
- WEAK is a lead, not a finding.
- A clean result does not mean a clean site. Most real operations come back clean.
- Hand-built sites leak. Commercial themes and cloned pages don't. When per-site analysis comes back empty, go to Step 9.

## Writing it up

Language that matches what this method can actually support:

| You found | Say | Don't say |
|---|---|---|
| One or two weak tells | "Contains elements consistent with a Chinese-language environment" | "Chinese" anything |
| Strong build tells (defaults, comments, data layer) | "Built in a Simplified Chinese-language environment" | "Run by China" / "a Chinese operation" |
| Build tells plus infrastructure plus timing | "Multiple independent indicators point to a Russian-speaking development environment" | "Attributed to Russia" |
| All of that plus corroboration from other sources | Now you can start talking about who | |

Always include the evidence itself (the actual comment, the actual font stack, the actual data field), the date you captured it, and an archive link. And say what you didn't find. "No build-environment tells; site uses a commercial WordPress theme" is a finding too.

## Common traps

Each of these produced a wrong answer at some point during calibration:

- Theme and plugin code was written by the theme author, not the operator.
- Popular Latin fonts with regional origins (PT Serif, Heebo, Cairo) are not tells.
- « » is normal punctuation in French, Russian, German and Turkish. 2024年3月12日 is the normal date format in Japanese.
- Short search patterns match inside random strings in minified code. "uCoz" turned up inside an obfuscated token on AP News.
- One comment, one odd word, or one font is thin. Look for patterns.
- `<html lang>` set to the target audience's language on a page full of copied English text is a template set for that audience, not the operator's language.
- Cloned pages (Doppelganger copies real outlets) carry the original outlet's tells, not the cloner's.

## Quick checklist

```
[ ] Captured: archive link, screenshots, HTML, time, browser language
[ ] Read the page: spacing, punctuation, homoglyphs, mixed scripts
[ ] html lang / charset / locale meta / renderer and x5 tags / ICP
[ ] Font stack: what's first in :root/html/body? What actually renders?
[ ] Source search for non-Latin text: comments, console messages, alt text, file names
[ ] Ruled out theme/plugin/vendor files
[ ] Data layer: system values or keys in another language?
[ ] Network and headers: regional services, CSP allowlist, server headers
[ ] Timestamps converted; bursts merged; enough of them to mean anything?
[ ] Earliest Wayback snapshot checked
[ ] Compared with related sites; distinctive bits pivoted on
[ ] Write-up says "environment", includes evidence, says what wasn't found
```
