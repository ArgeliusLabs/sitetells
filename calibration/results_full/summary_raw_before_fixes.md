# sitetells calibration results

- domains: 347  (mode: auto, 3171s)
- sitetells 0.1.0

## Covert and overt sites (does it find the attributed build environment?)

| Group | Campaign | Expected | Analysed | Detected (MOD+) | Weak only | Missed | Wrong env | Not analysable |
|---|---|---|---:|---:|---:|---:|---:|---:|
| covert_io | CopyCop / Storm-1516 | ru | 12 | 2 (16%) | 3 | 7 | 0 | 1 |
| covert_io | Doppelganger | ru | 18 | 0 (0%) | 5 | 12 | 1 | 14 |
| covert_io | Doppelganger / RRN | ru | 24 | 0 (0%) | 5 | 19 | 0 | 56 |
| covert_io | PAPERWALL | zh-Hans | 119 | 0 (0%) | 9 | 108 | 2 | 4 |
| covert_io | Portal Kombat / Pravda network | ru | 50 | 0 (0%) | 8 | 42 | 0 | 0 |
| covert_io | Storm-2035 | fa | 5 | 0 (0%) | 0 | 5 | 0 | 0 |
| overt_state | overt (self-declared) | mixed | 14 | 9 (64%) | 3 | 2 | 0 | 0 |

## Controls (does it wrongly flag normal sites?)

| Group | Analysed | False positives (MOD+) | Weak flags | Clean | Not analysable |
|---|---:|---:|---:|---:|---:|
| control_en | 14 | 2 | 2 | 10 | 1 |
| control_multilingual | 11 | 0 | 4 | 7 | 4 |

### Flagged controls

- apnews.com: FALSE_POSITIVE (MODERATE ru) keys: fw:uCoz (Russian site builder)@ru
- rfa.org: weak_flag (WEAK zh-Hans) keys: code-locale@ko;code-locale@my;code-locale@th;code-locale@vi;code-locale@zh-Hans;code-locale@zh-Hant;hdr:OpenResty (Chinese-origin, but used worldwide)@zh-Hans
- texastribune.org: weak_flag (WEAK ru) keys: font-foundry@ru
- theatlantic.com: FALSE_POSITIVE (MODERATE ru) keys: fw:DataLife Engine (Russian CMS)@ru
- who.int: weak_flag (WEAK ja) keys: font-component-first@ja;font-loaded@ja;switcher@ar;switcher@ru;switcher@zh-Hans
- rferl.org: weak_flag (WEAK fa) keys: comments@fa
- euronews.com: weak_flag (WEAK ar) keys: font-component-first@ar;hreflang@ar;hreflang@fa;hreflang@ru;hreflang@tr;mixed-script@ru;switcher@ar;switcher@fa;switcher@tr
- axios.com: weak_flag (WEAK fa) keys: code-locale@ar;code-locale@hi;code-locale@ja;code-locale@ru;code-locale@tr;code-locale@uk;code-locale@zh-Hans;code-locale@zh-Hant;code-tz@fa

## Site status

ok: 267, dead: 46, repurposed: 16, seized: 11, empty: 7

## Most common findings on detected/weak covert sites

- CopyCop / Storm-1516: nonlatin-filenames@ru (2), comments@ru (2), guillemets@ru (1)
- Doppelganger: guillemets@ru (3), switcher@ar (2), meta-locale@ru (1), switcher@ru (1), switcher@uk (1), font-foundry@ru (1), font-selfhosted@ru (1), font-fallback@ja (1), font-native-name@ja (1), font-loaded@ja (1)
- Doppelganger / RRN: guillemets@ru (5), font-loaded@ja (1), font-loaded@ru (1), hreflang@en (1)
- PAPERWALL: img:Rambler@ru (47), guillemets@ru (20), simplified-in-ja@zh-Hans (9), font-loaded@ru (7), font-foundry@ru (6), font-foundry@he (2), iso-offset@ru (2), marker:Roskomnadzor reference@ru (2), hdr:OpenResty (Chinese-origin, but used worldwide)@zh-Hans (1), font-loaded@he (1)
- Portal Kombat / Pravda network: font-fallback@ja (40), font-fallback@ko (40), font-fallback@zh-Hans (40), img:Yandex.Metrika analytics@ru (6), guillemets@ru (6), mixed-script@ru (2)
- Storm-2035: font-foundry@he (1), font-loaded@he (1)
