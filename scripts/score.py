#!/usr/bin/env python3
"""
Water Radar — Scoring Engine

Reads news items (JSON array from stdin or file), scores each on 5 dimensions,
filters by threshold, and outputs scored results.

Input JSON format (per item):
  { "title": "...", "summary": "...", "url": "...", "source": "...", "date": "ISO-8601" }

Usage:
  cat raw_news.json | python3 scripts/score.py
  python3 scripts/score.py raw_news.json
  python3 scripts/search.py --direct 2>/dev/null | python3 scripts/score.py
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import yaml

try:
    from dateutil import parser as dateutil_parser
except ImportError:
    dateutil_parser = None


AMOUNT_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:万元|亿元|万|亿|元|¥|RMB)")
STANDARD_ID_RE = re.compile(
    r"(?:GB|SL|CJ|JG|HJ|DL|NB)\s*(?:/\s*[TZ])?\s*\d+(?:[.\-—]\d+)*",
    re.IGNORECASE,
)
PATENT_ID_RE = re.compile(r"\bCN\s?\d{6,}[A-Z]?\b")
BREAKTHROUGH_RE = re.compile(r"(?:突破|首创|唯一|重磅|里程碑|填补|首个|首次|最大|典型)")
STOCK_CODE_RE = re.compile(r"\d{6}\.(?:SH|SZ|BJ)\b", re.IGNORECASE)


def find_project_root():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.exists(os.path.join(base, "profile.yaml")):
        return base
    if os.path.exists("profile.yaml"):
        return os.getcwd()
    return base


def load_config(root=None):
    if root is None:
        root = find_project_root()
    config_path = os.path.join(root, "profile.yaml")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_date(date_str):
    """Parse date string, return UTC datetime."""
    if not isinstance(date_str, str) or not date_str.strip():
        return None
    try:
        if dateutil_parser:
            dt = dateutil_parser.parse(date_str)
        else:
            # Fallback: try ISO format
            dt = datetime.fromisoformat(date_str.strip().replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError, OverflowError):
        return None


def score_actionability(text, config):
    """行动性 (30%): Has tender(30), policy(25), partnership(20), funding(15), no_action(0)"""
    if "招标" in text or "中标" in text or "成交" in text:
        return 30
    if "政策" in text or "标准" in text or "规范" in text:
        return 25
    if "签约" in text or "合作伙伴" in text or "落地" in text:
        return 20
    if "融资" in text or "资金" in text or "投资" in text:
        return 15
    return 0


def score_signal_strength(text):
    """信号强度 (25%): amount(15) + standard(20) + breakthrough(20) + stock(10), capped at 25"""
    sig = 0
    if AMOUNT_RE.search(text):
        sig += 15
    if STANDARD_ID_RE.search(text):
        sig += 20
    elif PATENT_ID_RE.search(text):
        sig += 15
    if BREAKTHROUGH_RE.search(text):
        sig += 20
    if STOCK_CODE_RE.search(text):
        sig += 10
    return min(sig, 25)


def score_recency(item_date):
    """时效性 (20%): <24h=20, <48h=14, <7d=8, else=0"""
    if item_date is None:
        return 0
    now = datetime.now(timezone.utc)
    diff_hours = (now - item_date).total_seconds() / 3600
    if diff_hours < 24:
        return 20
    if diff_hours < 48:
        return 14  # 70% of 20
    if diff_hours < 168:
        return 8   # 40% of 20
    return 0


def score_verifiability(text, item):
    """可验证性 (15%): amount(25) + entity(25) + doc_id(25) + url(25), normalized to 15"""
    v = 0
    if AMOUNT_RE.search(text):
        v += 25
    if len(str(item.get("source") or "")) > 2:
        v += 25
    if re.search(r'[A-Z0-9]{5,}', text):
        v += 25
    if item.get("url"):
        v += 25
    return round((v / 100) * 15, 1)


def score_domain_match(text, config):
    """领域匹配度 (10%): hit3+=10, hit2=8, hit1=6, hit0=2"""
    keywords = config.get("keywords", [])
    hit_count = sum(1 for kw in keywords if kw in text)
    if hit_count >= 3:
        return 10
    if hit_count == 2:
        return 8
    if hit_count == 1:
        return 6
    return 2


def is_noise(text, config):
    """Check if item matches any noise pattern."""
    for pattern in config.get("noise_patterns", []):
        if re.search(pattern, text):
            return True
    return False


def score_item(item, config):
    """Score a single news item across 5 dimensions."""
    text = f"{item.get('title') or ''} {item.get('summary') or ''}"

    # Noise check
    if is_noise(text, config):
        return {"score": 0, "noise": True, "score_breakdown": {}}

    item_date = parse_date(item.get("date", ""))

    a = score_actionability(text, config)
    s = score_signal_strength(text)
    r = score_recency(item_date)
    v = score_verifiability(text, item)
    d = score_domain_match(text, config)

    total = round(a + s + r + v + d, 1)

    return {
        "score": total,
        "noise": False,
        "score_breakdown": {
            "actionability": a,
            "signal_strength": s,
            "recency": r,
            "verifiability": v,
            "domain_match": d,
        },
    }


def normalize_url(url):
    """Normalize a URL so tracking parameters and cosmetic differences do not defeat dedupe."""
    if not isinstance(url, str) or not url.strip():
        return ""
    parsed = urlsplit(url.strip())
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    query = urlencode(
        [(k, v) for k, v in parse_qsl(parsed.query) if not k.lower().startswith("utm_")]
    )
    return urlunsplit(("", host, parsed.path.rstrip("/"), query, ""))


def dedupe_key(item):
    """Return the key used to collapse duplicate items."""
    url_key = normalize_url(item.get("url", ""))
    if url_key:
        return f"url:{url_key}"
    title = re.sub(r"\s+", " ", str(item.get("title") or "")).strip().lower()
    return f"title:{title}"


def dedupe_items(items):
    """Keep the highest-scoring item for each normalized URL (or title when the URL is missing)."""
    kept = {}
    for item in items:
        key = dedupe_key(item)
        if key not in kept or item.get("score", 0) > kept[key].get("score", 0):
            kept[key] = item
    return list(kept.values())


def build_parser():
    parser = argparse.ArgumentParser(
        prog="score.py",
        description="Score water-industry news items on five weighted dimensions.",
    )
    parser.add_argument("input", nargs="?", metavar="FILE",
                        help="JSON file to read; reads stdin when omitted")
    parser.add_argument("--threshold", type=float, default=None,
                        help="minimum score to pass (default: scoring.threshold in profile.yaml)")
    parser.add_argument("--dedupe", action="store_true",
                        help="collapse duplicate items by normalized URL (falls back to title)")
    parser.add_argument("--stats", action="store_true",
                        help="print a one-line summary to stderr")
    parser.add_argument("--direct", action="store_true", help=argparse.SUPPRESS)
    return parser


def configure_stdio():
    """Emit UTF-8 even when stdout is a Windows pipe with a legacy code page."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv=None):
    configure_stdio()
    args = build_parser().parse_args(argv)
    config = load_config()

    # Read input from file argument or stdin
    if args.input and args.input != "-":
        try:
            with open(args.input, "r", encoding="utf-8") as f:
                raw = f.read()
        except OSError as e:
            print(f"Cannot read input file: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        raw = sys.stdin.read()

    if not raw.strip():
        print("[]")
        return

    try:
        items = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}", file=sys.stderr)
        sys.exit(1)

    if not isinstance(items, list):
        print("Input must be a JSON array of news items.", file=sys.stderr)
        sys.exit(1)
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            print(f"Item at index {index} is not a JSON object.", file=sys.stderr)
            sys.exit(1)

    threshold = (args.threshold if args.threshold is not None
                 else config.get("scoring", {}).get("threshold", 60))
    scored = []
    noise_count = 0

    for item in items:
        result = score_item(item, config)
        item.update(result)
        if result.get("noise"):
            noise_count += 1
        elif result["score"] >= threshold:
            scored.append(item)

    if args.dedupe:
        scored = dedupe_items(scored)

    # Sort by score descending
    scored.sort(key=lambda x: x.get("score", 0), reverse=True)

    if args.stats:
        print(
            f"total={len(items)} noise={noise_count} passed={len(scored)} "
            f"threshold={threshold} dedupe={'on' if args.dedupe else 'off'}",
            file=sys.stderr,
        )

    print(json.dumps(scored, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
