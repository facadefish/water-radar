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

import json
import sys
import re
import os
import yaml
from datetime import datetime, timezone

try:
    from dateutil import parser as dateutil_parser
except ImportError:
    dateutil_parser = None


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
    if not date_str:
        return None
    try:
        if dateutil_parser:
            dt = dateutil_parser.parse(date_str)
        else:
            # Fallback: try ISO format
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, AttributeError):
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
    if re.search(r'\d+(\.\d+)?\s*(万元|亿元|万|元|¥|RMB)', text):
        sig += 15
    if re.search(r'[A-Z]{2,}[-/]?\d{3,}', text):
        sig += 20
    if re.search(r'(突破|首创|唯一|重磅|里程碑|填补)', text):
        sig += 20
    if re.search(r'[A-Z]{1,4}\s?\d{4,}', text):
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
    if re.search(r'\d+(\.\d+)?\s*(万元|亿元|元|¥|RMB)', text):
        v += 25
    if len(item.get("source", "")) > 2:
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
    text = f"{item.get('title', '')} {item.get('summary', '')}"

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


def main():
    config = load_config()

    # Read input from file argument or stdin
    if len(sys.argv) > 1 and sys.argv[1] not in ("--direct",):
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            raw = f.read()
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

    threshold = config.get("scoring", {}).get("threshold", 60)
    scored = []

    for item in items:
        result = score_item(item, config)
        item.update(result)
        if not result.get("noise") and result["score"] >= threshold:
            scored.append(item)

    # Sort by score descending
    scored.sort(key=lambda x: x.get("score", 0), reverse=True)

    print(json.dumps(scored, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
