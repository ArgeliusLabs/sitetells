# sitetells calibration results

- domains: 340  (mode: auto (archived run, rescored), 3171s)
- sitetells 0.1.0

## Covert and overt sites (does it find the attributed build environment?)

| Group | Campaign | Expected | Analysed | Detected (MOD+) | Weak only | Missed | Wrong env | Not analysable |
|---|---|---|---:|---:|---:|---:|---:|---:|
| covert_io | CopyCop / Storm-1516 | ru | 12 | 2 (16%) | 2 | 8 | 0 | 1 |
| covert_io | Doppelganger | ru | 18 | 0 (0%) | 5 | 13 | 0 | 14 |
| covert_io | Doppelganger / RRN | ru | 22 | 0 (0%) | 3 | 19 | 0 | 51 |
| covert_io | PAPERWALL | zh-Hans | 119 | 0 (0%) | 9 | 109 | 1 | 4 |
| covert_io | Portal Kombat / Pravda network | ru | 50 | 0 (0%) | 2 | 48 | 0 | 0 |
| covert_io | Storm-2035 | fa | 5 | 0 (0%) | 0 | 5 | 0 | 0 |
| overt_state | overt (self-declared) | mixed | 14 | 9 (64%) | 3 | 2 | 0 | 0 |

## Controls (does it wrongly flag normal sites?)

| Group | Analysed | False positives (MOD+) | Weak flags | Clean | Not analysable |
|---|---:|---:|---:|---:|---:|
| control_en | 14 | 0 | 2 | 12 | 1 |
| control_multilingual | 11 | 0 | 4 | 7 | 4 |

### Flagged controls

- axios.com: weak_flag (WEAK fa) keys: code-locale@ar;code-locale@hi;code-locale@ja;code-locale@ru;code-locale@tr;code-locale@uk;code-locale@zh-Hans;code-locale@zh-Hant;code-tz@fa
- texastribune.org: weak_flag (WEAK ru) keys: font-foundry@ru
- euronews.com: weak_flag (WEAK ar) keys: font-component-first@ar;hreflang@ar;hreflang@fa;hreflang@ru;hreflang@tr;mixed-script@ru;switcher@ar;switcher@fa;switcher@tr
- rfa.org: weak_flag (WEAK zh-Hans) keys: code-locale@ko;code-locale@my;code-locale@th;code-locale@vi;code-locale@zh-Hans;code-locale@zh-Hant;hdr:OpenResty (Chinese-origin, but used worldwide)@zh-Hans
- rferl.org: weak_flag (WEAK fa) keys: comments@fa
- who.int: weak_flag (WEAK ja) keys: font-component-first@ja;font-loaded@ja;switcher@ar;switcher@ru;switcher@zh-Hans

## Site status

ok: 265, dead: 46, repurposed: 14, seized: 9, empty: 6

## Most common findings on detected/weak covert sites

- CopyCop / Storm-1516: nonlatin-filenames@ru (2), comments@ru (2)
- Doppelganger: guillemets@ru (3), switcher@ar (2), font-loaded@ja (1), font-loaded@ru (1), meta-locale@ru (1), switcher@ru (1), switcher@uk (1), font-fallback@ja (1), font-native-name@ja (1), font-foundry@ru (1)
- Doppelganger / RRN: guillemets@ru (3), font-loaded@ja (1), font-loaded@ru (1), hreflang@en (1)
- PAPERWALL: img:Rambler@ru (47), simplified-in-ja@zh-Hans (9), font-loaded@ru (7), font-foundry@ru (6), iso-offset@ru (2), guillemets@ru (2), font-foundry@he (2), iso-offset@ko (1), lang-attr-mismatch@ko (1), nonlatin-attrs@ko (1)
- Portal Kombat / Pravda network: font-fallback@ja (40), font-fallback@ko (40), font-fallback@zh-Hans (40), img:Yandex.Metrika analytics@ru (6), mixed-script@ru (2)
- Storm-2035: font-foundry@he (1), font-loaded@he (1)
