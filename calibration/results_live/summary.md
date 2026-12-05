# sitetells calibration results

- domains: 347  (mode: live)
- sitetells 0.1.0

## Covert and overt sites (does it find the attributed build environment?)

| Group | Campaign | Expected | Analysed | Detected (MOD+) | Weak only | Missed | Wrong env | Not analysable |
|---|---|---|---:|---:|---:|---:|---:|---:|
| covert_io | CopyCop / Storm-1516 | ru | 1 | 0 (0%) | 0 | 1 | 0 | 12 |
| covert_io | Doppelganger | ru | 0 | 0 | 0 | 0 | 0 | 32 |
| covert_io | Doppelganger / RRN | ru | 1 | 0 (0%) | 0 | 1 | 0 | 79 |
| covert_io | PAPERWALL | zh-Hans | 105 | 0 (0%) | 9 | 94 | 2 | 18 |
| covert_io | Portal Kombat / Pravda network | ru | 8 | 0 (0%) | 1 | 7 | 0 | 42 |
| covert_io | Storm-2035 | fa | 0 | 0 | 0 | 0 | 0 | 5 |
| overt_state | overt (self-declared) | mixed | 8 | 7 (87%) | 0 | 1 | 0 | 6 |

## Controls (does it wrongly flag normal sites?)

| Group | Analysed | False positives (MOD+) | Weak flags | Clean | Not analysable |
|---|---:|---:|---:|---:|---:|
| control_en | 9 | 0 | 1 | 8 | 6 |
| control_multilingual | 10 | 0 | 4 | 6 | 5 |

### Flagged controls

- texastribune.org: weak_flag (WEAK ru) keys: font-foundry@ru
- euronews.com: weak_flag (WEAK ar) keys: font-component-first@ar;hreflang@ar;hreflang@fa;hreflang@ru;hreflang@tr;mixed-script@ru;switcher@ar;switcher@fa;switcher@tr
- rfa.org: weak_flag (WEAK zh-Hans) keys: code-locale@ko;code-locale@my;code-locale@th;code-locale@vi;code-locale@zh-Hans;code-locale@zh-Hant;hdr:OpenResty (Chinese-origin, but used worldwide)@zh-Hans
- rferl.org: weak_flag (WEAK fa) keys: comments@fa
- who.int: weak_flag (WEAK ja) keys: font-component-first@ja;font-loaded@ja;switcher@ar;switcher@ru;switcher@zh-Hans

## Site status

dead: 189, ok: 142, redirected: 11, empty: 4, repurposed: 1

## Most common findings on detected/weak covert sites

- Doppelganger / RRN: hreflang@en (1)
- PAPERWALL: img:Rambler@ru (51), guillemets@ru (10), simplified-in-ja@zh-Hans (9), font-foundry@ru (6), font-loaded@ru (6), iso-offset@ru (2), iso-offset@ko (2), font-foundry@he (2), lang-attr-mismatch@ko (1), nonlatin-attrs@ko (1)
- Portal Kombat / Pravda network: font-fallback@ar (5), font-fallback@ja (5), font-fallback@ko (5), font-fallback@zh-Hans (5), hreflang@ar (5), hreflang@ja (5), hreflang@ko (5), hreflang@tr (5), hreflang@zh-Hans (5), hreflang@uk (4)
