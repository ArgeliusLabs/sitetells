# Calibration

Every weight in sitetells started as a judgment call. This is where those judgment calls get checked against sites that someone else has already publicly attributed, so the tool's claims rest on "here's how it did on known cases" and not on "trust me."

The rule for the test set: a covert site only goes in if a government, a research lab, or a platform has publicly named it, and the source goes in the same row. Nothing here is my attribution.

## The test set

`calibration/domains.csv` has 340 domains. Each row has the domain, its group, the build environment the source attributed, the actor, the campaign, the source, a link, and a date to use for archived snapshots.

| Group | Campaign | Expected | Domains | Source |
|---|---|---|---:|---|
| covert_io | PAPERWALL | Simplified Chinese | 123 | [Citizen Lab, Feb 2024](https://citizenlab.ca/2024/02/paperwall-chinese-websites-posing-as-local-news-outlets-with-pro-beijing-content/), Confirmed Domains appendix |
| covert_io | Doppelganger | Russian | 32 | [US DOJ domain seizure, Sep 2024](https://www.justice.gov/opa/pr/justice-department-disrupts-covert-russian-government-sponsored-foreign-malign-influence) |
| covert_io | Doppelganger / RRN | Russian | 73 (sample of 637, minus 7 also on the DOJ list) | [VIGINUM RRN domain list](https://github.com/VIGINUM-FR/Rapports-Techniques) |
| covert_io | Portal Kombat / Pravda | Russian | 50 (sample) | [VIGINUM Portal Kombat domain list](https://github.com/VIGINUM-FR/Rapports-Techniques) |
| covert_io | CopyCop / Storm-1516 | Russian | 13 | Recorded Future Insikt Group reports, 2024 and 2025 |
| covert_io | Storm-2035 | Persian | 5 | [OpenAI, Aug 2024](https://openai.com/index/disrupting-a-covert-iranian-influence-operation/), also Microsoft MTAC |
| overt_state | (openly state-run English outlets) | mixed | 14 | CGTN, Global Times, China Daily, Xinhua, RT, TASS, Sputnik, Press TV, Taipei Times... |
| control_en | (English-language Western sites) | none | 15 | AP, NPR, Reuters, ProPublica, Bellingcat, local news... |
| control_multilingual | (Western sites that support many languages) | none | 15 | BBC, VOA, RFA, DW, UN, WHO, Euronews, IKEA... |

The overt state outlets are there because sitetells measures build environment, not intent. CGTN is openly built in China, so the tool should say so. If it can't spot the environment on sites that aren't even hiding, it has no business making claims about sites that are.

The two control groups test the thing that matters most: does it cry wolf on normal sites, including ones that legitimately support Chinese, Russian, Arabic and Persian readers?

## Running it

```bash
# live sites, and archived snapshots for anything dead, seized or repurposed
python calibration/calibrate.py

# live only
python calibration/calibrate.py --mode live

# one campaign, or one group
python calibration/calibrate.py --campaign PAPERWALL
python calibration/calibrate.py --group control_multilingual
```

Results go to `calibration/results/`: `results.csv` (one row per domain), `results.jsonl` (every finding), and `summary.md`.

Outcomes:
- detected: MODERATE or STRONG for the attributed environment (Chinese counts in either script)
- weak: only WEAK evidence for it
- missed: nothing for it
- wrong_env: MODERATE or above for some other environment
- for controls, any MODERATE or above for a foreign environment is a false positive

## Results (full run: live sites plus archived snapshots, December 2026)

340 domains. Live sites were analysed as they are now. Anything dead, seized, redirected or taken over by spam was analysed from the Wayback Machine snapshot closest to the date the source reported it. 265 sites could be analysed; the rest had no usable snapshot, or the snapshot was a seizure banner, a parking page or blank.

| Group | Campaign | Analysed | Detected | Weak only | Missed | Wrong env |
|---|---|---:|---:|---:|---:|---:|
| Covert | CopyCop / Storm-1516 (Russia) | 12 | 2 | 2 | 8 | 0 |
| Covert | Doppelganger, DOJ seizure (Russia) | 18 | 0 | 5 | 13 | 0 |
| Covert | Doppelganger / RRN, VIGINUM (Russia) | 22 | 0 | 3 | 19 | 0 |
| Covert | PAPERWALL (China) | 119 | 0 | 9 | 109 | 1 |
| Covert | Portal Kombat / Pravda (Russia) | 50 | 0 | 2 | 48 | 0 |
| Covert | Storm-2035 (Iran) | 5 | 0 | 0 | 5 | 0 |
| Overt | State media (China, Russia, Iran, Taiwan) | 14 | 9 | 3 | 2 | 0 |

| Controls | Analysed | False positives | Weak flags | Clean |
|---|---:|---:|---:|---:|
| English-language sites | 14 | 0 | 2 | 12 |
| Multilingual sites | 11 | 0 | 4 | 7 |

Full tables: `calibration/results_full/summary.md` and `results.csv`.

A note on how these numbers were produced. The raw run turned up 2 false positives on English controls (AP News, The Atlantic) plus a handful of other pattern bugs, all listed in the fixes table below. After fixing them, the saved findings from that same run were re-scored with the fixes applied, without refetching anything. The pre-fix summary is kept in `calibration/results_full/summary_raw_before_fixes.md` so the difference is visible. A fresh run will confirm the numbers.

### What that means

It's precise and not very sensitive, and that's the honest headline.

When sitetells says MODERATE or STRONG, it's been right. Zero false positives across 25 control sites, including VOA, RFA, RFE/RL, the UN, the WHO and Euronews, which are full of Chinese, Russian, Arabic and Persian support. It found the build environment on 9 of 14 openly state-run outlets, mostly from developer comments and debug messages left in the code. For example, Global Times and Xinhua log Chinese messages to the browser console (`播放结束,进入下一条`, "playback finished, moving to next"), and TASS and Sputnik have Russian ad-slot comments in their HTML.

On covert sites it detected 2 of 226, and both are good examples of exactly what it's built for. wval.news and usatimes.news (CopyCop, posing as US local news) have Russian comments in their hand-written CSS: "Основной стиль для меню" (main style for the menu), "=== ОБЩИЙ ФОН САЙТА ===" (overall site background), "Светло-серый" (light gray). Somebody wrote those styles by hand and took notes in Russian.

Everything else, it misses, and the reason is consistent across every campaign. PAPERWALL and Storm-2035 run commercial WordPress themes with Elementor, and Doppelganger clones real outlets' pages. The Pravda network is a clean single-page app. None of them have hand-written code with the builders' language in it. When the builders didn't write the code, there's nothing in the code to find.

What did show up was weak and in the content. Japanese-language PAPERWALL sites use Simplified Chinese characters that Japanese doesn't use (东京 for 東京, 日报 for 日報, 国际 for 国際). That's most of the PAPERWALL weak results, and the check came straight out of this calibration.

The 1 PAPERWALL "wrong environment" result is a site aimed at Korea whose `<html lang>` is Korean while most of the visible text is English copied from elsewhere. sitetells reads that as a Korean template. That's accurate about the template and wrong about the operator, which is a good reminder that this tool reports environment, not attribution.

So, in practice:
- A STRONG or MODERATE result is worth taking seriously.
- A clean result does not mean a site is clean. Most real operations come back clean.
- Hand-built sites leak. Commercial themes, page builders and cloned pages don't.
- Operations like PAPERWALL and Storm-2035 get caught at the network level. One example from this run: the archived snapshots of teorator.com, evenpolitics.com and niothinker.com (all Storm-2035) show Elementor Pro files regenerated within 10 minutes of each other on Wednesday 17 July 2024, between 07:46 and 07:55 UTC (11:16 to 11:25 in Tehran). Somebody updated all three sites in one sitting. Per-site analysis can't see that; the fingerprinting and comparison mode on the roadmap can.

## What calibration fixed

Every one of these came from a control site getting flagged, or from a covert site getting blamed on the wrong country. Each one has a regression test now.

| Problem | Where it showed up | Fix |
|---|---|---|
| "dcloud" (Chinese uni-app framework) matched inside "soundcloud" | Texas Tribune, Bellingcat | word boundaries on framework patterns |
| PT Serif (ParaType, Russian foundry) counted as a strong Russian tell | Texas Tribune (Newspack theme default) | fonts from Russian/Vietnamese foundries, and popular Latin-capable regional fonts like Heebo, Cairo and Kanit, are weak signals |
| A regex inside minified plugin JS was read as a "comment" and swallowed Cyrillic strings from the rest of the line | Seattle Times | skip plugin/vendor code, cap comment length, one JS comment is weak |
| A single Persian HTML comment in an embedded widget scored as strong | RFE/RL | a single comment of any kind is medium evidence, several are needed for strong |
| `--font-family-secondary` with an Arabic font first was read as the site's default font | Euronews | font variables only count as the global default if body/html uses them or the name says body/base/primary |
| One homoglyph in a language menu ("Pусский" with a Latin P) scored medium | Euronews | one mixed-script word is weak, it takes three or more for medium |
| Plain `<a href>` links to Rambler counted as "uses this service," and hotlinked images scored as infrastructure | PAPERWALL sites flagged as Russian | links ignored, and hotlinked or lazy-loaded images are low weight because they point at the content source, not the operator |
| Japanese and Korean PAPERWALL sites had Simplified Chinese characters that nothing checked for | PAPERWALL | new check: Simplified Chinese characters inside Japanese, Korean or Traditional Chinese text |
| The "CJK date format" check fired on Japanese pages, where 2024年3月12日 is just the normal date format | PAPERWALL (it briefly inflated the detection count) | date check skipped on Japanese, Chinese and Korean pages |
| Russian comments in a commercial WordPress theme's JS made an Iranian site look Russian | niothinker.com (Storm-2035) | theme code is skipped like plugin code, since the theme author wrote it |
| Short CMS name patterns matched inside random strings: "uCoz" in an obfuscated token, "dle_root" inside `HomepageMiddle_root` | AP News, The Atlantic, a PAPERWALL image filename | word boundaries and real path anchors on every framework pattern |
| Guillemets « » counted as a Russian tell on French, German and Turkish pages, where they're native punctuation | PAPERWALL, Doppelganger | guillemets and № only count on English pages |
| A news article mentioning Roskomnadzor counted as Russian infrastructure | PAPERWALL Russian-language sites | removed |
| Japanese font names deep in a fallback list scored as strong | spiegel.agency (Doppelganger clone of a real outlet's CSS) | native-script font names are strong only when they come first in the stack |
| 7 domains appeared twice (on both the DOJ and VIGINUM lists) | Doppelganger | one row per domain, both sources noted |
| archive.org throttled the run (429s and timeouts) | first archived test run | shared rate limit, retries with backoff, save-as-you-go and `--resume` |

## Re-running it

```bash
python calibration/calibrate.py --mode auto --workers 4 --max-assets 5 --out calibration/results_new
```

The full archived run took about 53 minutes. Results are saved after every site, so if it gets interrupted, run the same command with `--resume`. Sites that failed because archive.org throttled the run can be retried with `--retry-from calibration/results_new/results.csv`.

## Limits of this calibration

- Sample sizes for some groups are small (5 Storm-2035 domains, 15 controls per group).
- Archived snapshots aren't always complete. Some CSS and JS files were never captured, so archived sites may be under-analysed.
- Controls were picked by hand. Some major sites block automated requests, so they couldn't be analysed.
- Campaigns that reuse one template across many domains count each domain separately. Read per-campaign numbers with that in mind.
- "Detected" means the tool found the attributed build environment. It says nothing about whether a site is covert, coordinated or malicious. That judgment is always the analyst's.
