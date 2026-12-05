#!/usr/bin/env python3
"""
Calibrate sitetells against publicly attributed influence-operation sites and controls.

Every covert domain in domains.csv comes from a public report (Citizen Lab, US DOJ, VIGINUM,
OpenAI / Microsoft, Recorded Future). The point is to measure how often sitetells finds the
build environment the report attributed, and how often it wrongly flags normal sites.

Usage:
    python calibration/calibrate.py                    # live sites, archived copy for dead ones
    python calibration/calibrate.py --mode live        # live only (dead sites are reported as dead)
    python calibration/calibrate.py --mode wayback     # always use the snapshot nearest report_date
    python calibration/calibrate.py --group covert_io --campaign PAPERWALL --limit 20
    python calibration/calibrate.py --workers 8 --out calibration/results

Outputs (in --out): results.csv, results.jsonl (full findings), summary.md
"""

import argparse
import concurrent.futures as cf
import csv
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import sitetells as st  # noqa: E402

RANK = {None: 0, "WEAK": 1, "MODERATE": 2, "STRONG": 3}
NAME = {v: k for k, v in RANK.items()}

DEAD_TITLE = re.compile(
    r"(casino|slot|judi|togel|gacor|bet(ting)?\b|cá độ|poker|domain (is )?for sale|buy this domain|"
    r"parked|this domain has been seized|seized by|godaddy|sedo|hugedomains|dan\.com|"
    r"account suspended|coming soon|index of /|default web site page|welcome to nginx|"
    r"it works!|site not found|domain expired)", re.I)


def page_status(rep, requested):
    """ok / dead / redirected / repurposed / seized / empty, judged from a report."""
    if rep.get("errors") and not rep.get("final_url"):
        return "dead", rep["errors"][0][:80]
    errs = " ".join(rep.get("errors") or [])
    if "could not fetch page" in errs and "web.archive.org" in errs:
        return "archive_error", errs[:80]  # archive.org throttled or timed out; worth a re-run
    if "could not fetch page" in errs or "no Wayback snapshot" in errs:
        return "dead", errs[:80]
    final = (re.sub(r"^\w+://", "", rep.get("final_url") or "").split("/")[0]).split(":")[0].lower()
    if final and st.reg_domain(final) != st.reg_domain(requested):
        return "redirected", f"-> {final}"
    title = (rep.get("details") or {}).get("page_title", "")
    if re.search(r"seized", title, re.I):
        return "seized", title[:60]
    if DEAD_TITLE.search(title or ""):
        return "repurposed", title[:60]
    vis = rep.get("page_language", {}).get("visible_scripts") or {}
    if not vis:
        return "empty", "no visible text"
    return "ok", ""


def env_level(rep, env):
    """Best verdict level for the expected environment. Chinese counts either script."""
    regs = {"zh-Hans": ("zh-Hans", "zh-Hant"), "zh-Hant": ("zh-Hant", "zh-Hans")}.get(env, (env,))
    best = 0
    for v in rep.get("scorecard", []):
        if v["region"] in regs:
            best = max(best, RANK[v["level"]])
    if env.startswith("zh"):
        for line in rep.get("bottom_line", []):
            m = re.search(r"Chinese-language build environment overall: (STRONG|MODERATE|WEAK)", line)
            if m:
                best = max(best, RANK[m.group(1)])
    if env == "ru":
        for v in rep.get("scorecard", []):
            if v["region"] == "uk":
                best = max(best, RANK[v["level"]])
    return NAME[best]


def foreign_max(rep):
    best, who = 0, ""
    content = rep.get("page_language", {}).get("content_region")
    for v in rep.get("scorecard", []):
        if v["region"] != content and RANK[v["level"]] > best:
            best, who = RANK[v["level"]], v["region"]
    return NAME[best], who


def run_one(row, mode, timeout, max_assets):
    dom = row["domain"]
    base = dict(timeout=timeout, max_assets=max_assets, no_lookups=True, no_color=True)
    attempts = []
    if mode in ("live", "auto"):
        rep = st.analyze("https://" + dom, st.default_args(**base))
        rep.setdefault("details", {})
        status, why = page_status(rep, dom)
        attempts.append(("live", status, why))
        if status == "ok" or mode == "live":
            return rep, "live", status, why, attempts
    when = row.get("report_date") or "latest"
    rep = st.analyze("https://" + dom, st.default_args(wayback=when, **base))
    rep.setdefault("details", {})
    status, why = page_status(rep, dom)
    attempts.append(("wayback", status, why))
    return rep, "wayback " + str(rep["details"].get("wayback_snapshot", "")), status, why, attempts


def outcome(row, rep, status):
    if status != "ok":
        return "skipped"
    exp = row["expected_env"]
    if exp == "none":
        lvl, who = foreign_max(rep)
        return {"STRONG": "FALSE_POSITIVE", "MODERATE": "FALSE_POSITIVE", "WEAK": "weak_flag"}.get(lvl, "clean")
    lvl = env_level(rep, exp)
    if lvl in ("STRONG", "MODERATE"):
        return "detected"
    other, who = foreign_max(rep)
    if RANK[other] >= 2:
        return "wrong_env"
    return "weak" if lvl == "WEAK" else "missed"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--domains", default=os.path.join(HERE, "domains.csv"))
    ap.add_argument("--mode", choices=["auto", "live", "wayback"], default="auto")
    ap.add_argument("--group")
    ap.add_argument("--campaign", help="substring match on campaign")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--max-assets", type=int, default=8)
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--wayback-concurrency", type=int, default=2,
                    help="max simultaneous requests to archive.org across all workers (default 2)")
    ap.add_argument("--resume", action="store_true",
                    help="keep the sites already finished in --out and only run the rest "
                         "(results are saved after every site, so an interrupted run loses nothing)")
    ap.add_argument("--retry-from", help="a previous results.csv: only re-run rows that were "
                                         "archive_error or error there")
    args = ap.parse_args()

    st.set_wayback_concurrency(args.wayback_concurrency)
    rows = list(csv.DictReader(open(args.domains, encoding="utf-8")))
    if args.retry_from:
        redo = {r["domain"] for r in csv.DictReader(open(args.retry_from, encoding="utf-8"))
                if r["status"] in ("archive_error", "error")}
        rows = [r for r in rows if r["domain"] in redo]
    if args.group:
        rows = [r for r in rows if r["group"] == args.group]
    if args.campaign:
        rows = [r for r in rows if args.campaign.lower() in r["campaign"].lower()]
    if args.limit:
        rows = rows[: args.limit]
    os.makedirs(args.out, exist_ok=True)
    cols = list(rows[0].keys()) + ["source_used", "status", "status_note", "presents_as", "expected_level",
                                   "top_foreign", "outcome", "finding_keys"]
    partial_path = os.path.join(args.out, "results.partial.csv")
    jsonl_path = os.path.join(args.out, "results.jsonl")
    done = []
    if args.resume and os.path.exists(partial_path):
        done = list(csv.DictReader(open(partial_path, encoding="utf-8")))
        finished = {r["domain"] for r in done}
        rows = [r for r in rows if r["domain"] not in finished]
        print(f"resuming: {len(finished)} already done", file=sys.stderr)
    else:
        with open(partial_path, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=cols).writeheader()
        open(jsonl_path, "w").close()
    print(f"calibrating {len(rows)} domains, mode={args.mode}, workers={args.workers}", file=sys.stderr)

    results = [(r, None) for r in done]
    t0 = time.time()
    with cf.ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(run_one, r, args.mode, args.timeout, args.max_assets): r for r in rows}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            row = futs[fut]
            try:
                rep, source, status, why, attempts = fut.result()
            except Exception as e:  # noqa: BLE001
                rep, source, status, why, attempts = {}, "error", "error", f"{type(e).__name__}: {e}"[:100], []
            res = dict(row)
            res.update({
                "source_used": source, "status": status, "status_note": why,
                "presents_as": st.presents_label(rep.get("page_language", {}).get("content_region", "en"),
                                                 rep.get("page_language", {}).get("html_lang") or "") if rep else "",
                "expected_level": env_level(rep, row["expected_env"]) if rep and row["expected_env"] != "none" else "",
                "top_foreign": "%s %s" % foreign_max(rep) if rep else "",
                "outcome": outcome(row, rep, status) if rep else "skipped",
                "finding_keys": ";".join(sorted({f["key"] + "@" + f["region"] for f in rep.get("findings", [])})) if rep else "",
            })
            results.append((res, rep))
            with open(partial_path, "a", newline="", encoding="utf-8") as f:  # save as we go
                csv.DictWriter(f, fieldnames=cols).writerow({k: res.get(k, "") for k in cols})
            with open(jsonl_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"row": res, "report": rep}, ensure_ascii=False, default=str) + "\n")
            print(f"[{i}/{len(rows)}] {row['domain']:32} {status:10} {res['outcome']:15} {res['top_foreign']}",
                  file=sys.stderr)

    with open(os.path.join(args.out, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for res, _ in sorted(results, key=lambda x: (x[0]["group"], x[0]["campaign"], x[0]["domain"])):
            w.writerow({k: res.get(k, "") for k in cols})
    summary = summarize([r for r, _ in results], args, time.time() - t0)
    with open(os.path.join(args.out, "summary.md"), "w", encoding="utf-8") as f:
        f.write(summary)
    print(summary)


def summarize(results, args, secs):
    out = ["# sitetells calibration results", "",
           f"- domains: {len(results)}  (mode: {args.mode}, {int(secs)}s)",
           f"- sitetells {st.__version__}", ""]
    by = defaultdict(list)
    for r in results:
        by[(r["group"], r["campaign"] or "-")].append(r)
    out += ["## Covert and overt sites (does it find the attributed build environment?)", "",
            "| Group | Campaign | Expected | Analysed | Detected (MOD+) | Weak only | Missed | Wrong env | Not analysable |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for (g, c), rs in sorted(by.items()):
        if g.startswith("control"):
            continue
        oc = Counter(r["outcome"] for r in rs)
        n = len(rs) - oc["skipped"]
        pct = f" ({100 * oc['detected'] // n}%)" if n else ""
        envs = sorted({r["expected_env"] for r in rs})
        out.append(f"| {g} | {c} | {envs[0] if len(envs) == 1 else 'mixed'} | {n} | {oc['detected']}{pct} | {oc['weak']} | "
                   f"{oc['missed']} | {oc['wrong_env']} | {oc['skipped']} |")
    out += ["", "## Controls (does it wrongly flag normal sites?)", "",
            "| Group | Analysed | False positives (MOD+) | Weak flags | Clean | Not analysable |",
            "|---|---:|---:|---:|---:|---:|"]
    for (g, c), rs in sorted(by.items()):
        if not g.startswith("control"):
            continue
        oc = Counter(r["outcome"] for r in rs)
        n = len(rs) - oc["skipped"]
        out.append(f"| {g} | {n} | {oc['FALSE_POSITIVE']} | {oc['weak_flag']} | {oc['clean']} | {oc['skipped']} |")
    fps = [r for r in results if r["outcome"] in ("FALSE_POSITIVE", "weak_flag")]
    if fps:
        out += ["", "### Flagged controls", ""]
        out += [f"- {r['domain']}: {r['outcome']} ({r['top_foreign']}) keys: {r['finding_keys'][:200]}" for r in fps]
    st_counts = Counter(r["status"] for r in results)
    out += ["", "## Site status", "", ", ".join(f"{k}: {v}" for k, v in st_counts.most_common()), ""]
    # which findings carry detection, per campaign
    out += ["## Most common findings on detected/weak covert sites", ""]
    for (g, c), rs in sorted(by.items()):
        if g != "covert_io":
            continue
        keys = Counter()
        for r in rs:
            if r["outcome"] in ("detected", "weak", "missed", "wrong_env"):
                keys.update(k for k in r["finding_keys"].split(";") if k)
        if keys:
            out.append(f"- {c}: " + ", ".join(f"{k} ({n})" for k, n in keys.most_common(10)))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
