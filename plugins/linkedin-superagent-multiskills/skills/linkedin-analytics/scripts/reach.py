"""Compare public organic member posts at the same age using owner analytics."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path

IDENTITY = ("account", "post_id", "scope", "age_hours")
COUNTS = ("impressions", "members_reached", "profile_viewers", "qualified_participants", "saves", "sends",
          "followers_gained", "link_visits")
OUTCOMES = ("estimated_external_impressions", "out_of_network_pct",
            "profile_viewers_per_1000", "qualified_participants_per_1000")


def number(raw, *, percent=False, count=False):
    text = (raw or "").strip()
    if text.lower() in {"", "n/a", "unknown", "—", "-"}:
        return None
    if percent:
        text = text.removesuffix("%").strip()
    pattern = r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)"
    if not count:
        pattern += r"(?:\.[0-9]+)?"
    if not re.fullmatch(pattern, text):
        raise ValueError(f"invalid numeric value {raw!r}")
    digits = text.replace(",", "")
    value = int(digits) if count else float(digits)
    if not math.isfinite(value) or (percent and value > 100):
        raise ValueError(f"value out of range {raw!r}")
    return value


def read_snapshots(path, account, hours, tolerance):
    candidates = defaultdict(list)
    exclusions = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames or []
        required = set(IDENTITY) | {"impressions"}
        if hours is None:
            required.discard("age_hours")
        missing = required.difference(headers)
        if missing:
            raise ValueError("missing columns: " + ", ".join(sorted(missing)))
        if len(set(headers)) != len(headers):
            raise ValueError("duplicate column names")
        for line, raw in enumerate(reader, start=2):
            try:
                if None in raw:
                    raise ValueError("extra cell; quote counts containing commas")
                if (raw["account"] or "").strip().casefold() != account.strip().casefold():
                    raise ValueError("different account")
                if (raw["scope"] or "").strip().lower() != "public-member-organic":
                    raise ValueError("outside organic public member scope")
                post = (raw["post_id"] or "").strip()
                age = number(raw.get("age_hours"))
                if not post or (hours is not None and age is None):
                    raise ValueError("missing post ID or observation age")
                if hours is not None and abs(age - hours) > tolerance:
                    raise ValueError("outside observation window")
                snapshot = {key: number(raw.get(key), count=True) for key in COUNTS}
                pct = number(raw.get("out_of_network_pct"), percent=True)
                pair = (raw.get("pair") or "").strip()
                arm = (raw.get("arm") or "").strip().lower()
                if (pair or arm) and (not pair or arm not in {"control", "trial"}):
                    raise ValueError("paired posts need a pair ID and control or trial arm")
                snapshot.update(post_id=post, age_hours=age, out_of_network_pct=pct,
                                pair=pair, arm=arm)
                candidates[post].append((line, snapshot))
            except ValueError as exc:
                exclusions.append({"line": line, "reason": str(exc)})
    return candidates, exclusions


def analyze(path, account, hours=72, tolerance=6):
    if not account.strip() or (hours is not None and not (math.isfinite(hours) and hours > 0)):
        raise ValueError("supply an account and positive target age")
    if hours is not None and not (math.isfinite(tolerance) and 0 <= tolerance < hours):
        raise ValueError("tolerance must be nonnegative and smaller than target age")
    candidates, exclusions = read_snapshots(path, account, hours, tolerance)
    posts = []
    for post, records in candidates.items():
        # One observation per post. Prefer the earlier reading in an equal-distance tie.
        if hours is not None:
            records.sort(key=lambda entry: (abs(entry[1]["age_hours"] - hours), entry[1]["age_hours"]))
        line, selected = records[0]
        same_age = [row for _, row in records if hours is None or row["age_hours"] == selected["age_hours"]]
        if any(row != selected for row in same_age):
            exclusions.extend({"line": n, "reason": "conflicting snapshots for " + post}
                              for n, _ in records)
            continue
        for other_line, _ in records[1:]:
            exclusions.append({"line": other_line, "reason": "duplicate or farther snapshot for " + post})
        impressions = selected["impressions"]
        if not impressions:
            exclusions.append({"line": line, "reason": "missing or zero impressions for " + post})
            continue
        pct = selected["out_of_network_pct"]
        selected["estimated_external_impressions"] = None if pct is None else impressions * pct / 100
        for key in ("profile_viewers", "qualified_participants"):
            count = selected[key]
            selected[key + "_per_1000"] = None if count is None else count * 1000 / impressions
        posts.append(selected)

    by_pair = defaultdict(list)
    for post in posts:
        if hours is not None and post["pair"]:
            by_pair[post["pair"]].append(post)
    pairs = []
    for label, items in sorted(by_pair.items()):
        arms = {row["arm"]: row for row in items}
        if len(items) != 2 or set(arms) != {"control", "trial"}:
            pairs.append({"pair": label, "status": "needs one distinct post per arm"})
            continue
        deltas = {}
        for metric in OUTCOMES:
            control, trial = arms["control"][metric], arms["trial"][metric]
            deltas[metric] = None if control is None or trial is None else trial - control
        pairs.append({"pair": label, "control": arms["control"]["post_id"],
                      "trial": arms["trial"]["post_id"], "deltas": deltas})
    medians = {}
    if hours is not None:
        for metric in OUTCOMES:
            known = [row[metric] for row in posts if row[metric] is not None]
            medians[metric] = {"n": len(known), "median": statistics.median(known) if known else None}
    return {"account": account, "target_hours": hours, "tolerance_hours": tolerance if hours is not None else None,
            "posts": posts, "medians": medians, "pairs": pairs, "excluded": exclusions}


def display(value):
    return "unknown" if value is None else f"{value:,.2f}".rstrip("0").rstrip(".")


def render(report):
    window = "Descriptive snapshots" if report["target_hours"] is None else (
        f"{report['target_hours']:g}h ± {report['tolerance_hours']:g}h"
    )
    lines = [f"{report['account']} | {window}",
             f"{len(report['posts'])} included posts | {len(report['excluded'])} excluded rows",
             "Post | Impressions | Outside (%) | Estimated external impressions | Profile viewers/1k | Qualified participants/1k"]
    for row in report["posts"]:
        keys = ("impressions", "out_of_network_pct", "estimated_external_impressions",
                "profile_viewers_per_1000", "qualified_participants_per_1000")
        lines.append(" | ".join([row["post_id"]] + [display(row[k]) for k in keys]))
    for metric, summary in report["medians"].items():
        lines.append(f"Median {metric} = {display(summary['median'])} (n={summary['n']})")
    for pair in report["pairs"]:
        detail = pair.get("status") or ", ".join(f"{k} {display(v)}" for k, v in pair["deltas"].items())
        lines.append(f"Pair {pair['pair']} (trial minus control): {detail}")
    for row in report["excluded"]:
        lines.append(f"Excluded input row {row['line']}: {row['reason']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--account", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--hours", type=float, default=72)
    mode.add_argument("--snapshot", action="store_true",
                      help="describe individual posts of unknown or different ages without comparing them")
    parser.add_argument("--tolerance", type=float, default=6)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = analyze(args.csv, args.account, None if args.snapshot else args.hours, args.tolerance)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(report, indent=2, allow_nan=False) if args.json else render(report))


if __name__ == "__main__":
    main()
