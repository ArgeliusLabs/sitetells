# Calibration

Every weight in sitetells started as a judgment call. This is where those judgment calls get checked against sites that someone else has already publicly attributed, so the tool's claims rest on "here's how it did on known cases" and not on "trust me."

The rule for the test set: a covert site only goes in if a government, a research lab, or a platform has publicly named it, and the source goes in the same row. Nothing here is my attribution.

## The test set

`calibration/domains.csv` has 347 domains. Each row has the domain, its group, the build environment the source attributed, the actor, the campaign, the source, a link, and a date to use for archived snapshots.

| Group | Campaign | Expected | Domains | Source |
|---|---|---|---:|---|
| covert_io | PAPERWALL | Simplified Chinese | 123 | [Citizen Lab, Feb 2024](https://citizenlab.ca/2024/02/paperwall-chinese-websites-posing-as-local-news-outlets-with-pro-beijing-content/), Confirmed Domains appendix |
| covert_io | Doppelganger | Russian | 32 | [US DOJ domain seizure, Sep 2024](https://www.justice.gov/opa/pr/justice-department-disrupts-covert-russian-government-sponsored-foreign-malign-influence) |
| covert_io | Doppelganger / RRN | Russian | 80 (sample of 637) | [VIGINUM RRN domain list](https://github.com/VIGINUM-FR/Rapports-Techniques) |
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

## Results so far (live sites, December 2026)

From the first live run. Most of the Russian and Iranian domains are dead, seized, or taken over by gambling spam, so they need the archived run (see below).

| Group | Analysed | Detected | Weak only | Missed | Wrong env |
|---|---:|---:|---:|---:|---:|
| Overt state media | 8 | 7 (87%) | 0 | 1 | 0 |
| PAPERWALL | 105 | 0 (0%) | 9 | 94 | 2 |
| Portal Kombat / Pravda | 8 | 0 | 1 | 7 | 0 |

| Controls | Analysed | False positives | Weak flags | Clean |
|---|---:|---:|---:|---:|
| English-language sites | 9 | 0 | 1 | 8 |
| Multilingual sites | 10 | 0 | 4 | 6 |

Full table: `calibration/results_live/summary.md`.

### What that means

It's precise and not very sensitive, and that's the honest headline.

When sitetells says MODERATE or STRONG, it's been right. It found the build environment on 7 of 8 openly state-run outlets, and it threw zero false positives across the controls, including sites like VOA, RFA, RFE/RL, the UN and Euronews that are full of Chinese, Russian, Arabic and Persian support.

It does not catch professional operations that build on stock tooling. That's the big lesson from PAPERWALL. Those 100+ sites run commercial WordPress themes (SmartMag, Soledad) with Elementor. Time zones are set to the target country, and there's no Chinese anywhere in the markup. The Pravda network is a clean single-page app with no Russian strings, comments, locale defaults or source maps. When the builders didn't write the code, there's nothing in the code to find.

What did show up on PAPERWALL was in the content. Japanese-language sites used Simplified Chinese characters that Japanese doesn't use (东京 for 東京, 日报 for 日報, 国际 for 国際). That accounts for most of the 9 weak results, and the check for Simplified Chinese inside Japanese, Korean and Traditional Chinese text came straight out of this calibration. It's a real tell, but on its own it only gets to WEAK, which is where it belongs.

The 2 "wrong environment" PAPERWALL results are sites aimed at Korea and Japan whose `<html lang>` is set to the target language while most of the visible text is English copied from elsewhere. sitetells reads that as a Korean or Japanese template. That's technically accurate about the template and wrong about the operator, which is a good reminder that this tool reports environment, not attribution.

So, in practice:
- A STRONG or MODERATE result is worth taking seriously.
- A clean result does not mean a site is clean. Lots of real operations will come back clean.
- Sites operations build themselves (custom templates, hand-rolled apps) leak a lot more than ones built on commercial themes.
- Operations like PAPERWALL get caught at the network level (shared IPs, shared newswire content, hotlinked images, identical theme setups across 100 domains). That's what the fingerprinting and pivoting mode on the roadmap is for.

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

## The archived run (still to do)

Most of the Russian and Iranian domains are gone. Archived copies near each report date can still be analysed, and `--wayback` was added to sitetells for exactly this. The sandbox this was built in can't reach web.archive.org, so this part needs to run on a normal machine:

```bash
python calibration/calibrate.py --mode auto --out calibration/results_full
```

That pulls the snapshot nearest each row's `report_date` for anything dead, seized, redirected or repurposed. Expect it to take a while (archive.org is slow). Use `--campaign Doppelganger` to do one campaign at a time.

## Limits of this calibration

- Sample sizes for some groups are small (5 Storm-2035 domains, 15 controls per group).
- Controls were picked by hand. Some major sites block automated requests, so they couldn't be analysed.
- Campaigns that reuse one template across many domains count each domain separately. Read per-campaign numbers with that in mind.
- "Detected" means the tool found the attributed build environment. It says nothing about whether a site is covert, coordinated or malicious. That judgment is always the analyst's.
