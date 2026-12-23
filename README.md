<h1 align="center">Water Radar</h1>

<p align="center"><strong>Turn the daily flood of water-industry news into a short, scored briefing.</strong><br/>
An open agent skill that searches 水务 sources, scores every item on five weighted dimensions, and keeps only what is actually worth acting on.</p>

<p align="center">
  <a href="README.zh-CN.md">中文</a> ·
  <a href="SKILL.md">SKILL.md</a> ·
  <a href="examples/sample-output.md">Sample briefing</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2f6f4e?style=flat-square"></a>
  <a href="https://github.com/facadefish/water-radar/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/facadefish/water-radar/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="#quickstart"><img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square"></a>
  <a href="#skill"><img alt="Agent skill" src="https://img.shields.io/badge/AI%20agent-skill-6b46c1?style=flat-square"></a>
  <a href="#faq"><img alt="No API key" src="https://img.shields.io/badge/scoring-no%20API%20key-0f766e?style=flat-square"></a>
  <a href="#quickstart"><img alt="Output" src="https://img.shields.io/badge/output-JSON%20%2B%20Markdown-475569?style=flat-square"></a>
</p>

![Water Radar pipeline](docs/images/water-radar-flow.svg)

<a id="toc"></a>
## Contents

| Start here | How it works | Reference |
|---|---|---|
| [Why Water Radar](#why) | [Pipeline](#pipeline) | [Scoring model](#scoring) |
| [Quick start](#quickstart) | [Configuration](#config) | [Use as an agent skill](#skill) |
| [FAQ](#faq) | [Project layout](#structure) | [Known limits](#limits) |

<a id="why"></a>
## Why Water Radar

Water-industry intel arrives as a firehose: policy notices, tender announcements, pilot wins, funding news, conference ads and recruitment posts, all in the same feed. Reading it manually costs an hour a day; keyword alerts miss the useful half.

Water Radar narrows the feed with a transparent, tunable score instead of a black box:

- **Actionability first** — tenders, awards, policy and funding outrank commentary
- **Hard signals get weight** — amounts, standard numbers, document IDs, named entities
- **Recency decays** — 24 hours score full, 48 hours 70%, a week 40%
- **Verifiability counts** — items with amounts, entities and links score higher
- **Noise is excluded** — recruitment, ads and exhibition notices are dropped, not down-ranked
- **No API key, no database, no service** — two Python scripts and a YAML file you own

<a id="pipeline"></a>
## Pipeline

1. `profile.yaml` defines search queries (grouped by source layer), core keywords and scoring weights
2. `scripts/search.py` turns them into structured search tasks (JSON) — or runs Firecrawl directly in `--direct` mode
3. Your agent (or Firecrawl) performs the searches and saves results as `raw_news.json`
4. `scripts/score.py` scores each item on five dimensions, drops noise, filters at the threshold and sorts by score
5. The surviving items become a Markdown briefing (or stay as JSON for your own pipeline)

<a id="quickstart"></a>
## Quick start

```bash
git clone https://github.com/facadefish/water-radar.git
cd water-radar
./scripts/setup.sh          # creates venv/ and installs requirements
source venv/bin/activate
```

Generate the search tasks:

```bash
python3 scripts/search.py > tasks.json
```

Run the searches with your agent or any search tool, save the collected items to `raw_news.json` in this shape:

```json
[
  {
    "title": "某市水务工程招标公告",
    "summary": "关于建设 XX 污水处理厂的招标公告……",
    "url": "https://example.com/123",
    "source": "中国招标网",
    "date": "2026-04-09T10:00:00+08:00"
  }
]
```

Then score and filter:

```bash
python3 scripts/score.py raw_news.json > scored_news.json
# or: cat raw_news.json | python3 scripts/score.py > scored_news.json
```

Useful flags: `--threshold N` overrides the profile threshold, `--dedupe` collapses duplicate URLs or titles, and `--stats` prints a one-line summary to stderr.

Direct mode, if you have a Firecrawl key (search + collect in one step):

```bash
export FIRECRAWL_API_KEY=...
python3 scripts/search.py --direct 2>/dev/null | python3 scripts/score.py > scored_news.json
```

A worked example of the final briefing is in [examples/sample-output.md](examples/sample-output.md).

Run the unit tests (no key needed):

```bash
python3 -m unittest discover -s tests -v
```

<a id="scoring"></a>
## Scoring model

Every item gets a score out of 100:

| Dimension | Weight | What earns points |
|---|---|---|
| Actionability | 30% | 招标 / 中标 / 成交 (30), 政策 / 标准 (25), 签约 / 合作 / 落地 (20), 融资 / 资金 / 投资 (15) |
| Signal strength | 25% | Monetary amounts, standard and patent IDs, breakthrough terms, stock-market mentions |
| Recency | 20% | ≤24 h full, ≤48 h 70%, ≤7 days 40%, older decays away |
| Verifiability | 15% | Concrete amounts, named entities, document IDs, a working URL |
| Domain fit | 10% | Count of core water-industry keywords in title + summary |

**Threshold 60** by default. Items above it pass; recruitment, advertising and exhibition notices are marked as noise and excluded regardless of score. Every number here is adjustable in `profile.yaml`.

<a id="config"></a>
## Configuration

`profile.yaml` is the whole control surface:

```yaml
sources:
  policy:
    queries: ["水利部 政策 标准 最新"]
  industry:
    queries: ["智慧水务 中标 招标 成交", "水务 AI 大模型 应用"]
  procurement:
    queries: ["智慧水务 采购 site:ccgp.gov.cn"]

scoring:
  threshold: 60

keywords:
  - "智慧水务"
  - "数字孪生"
  - "漏损控制"
```

`profiles/water-full.yaml` documents every available option, including weights and per-source layers.

<a id="skill"></a>
## Use as an agent skill

This repo is a plain agent skill: point an agent that supports the skill format (Claude, GPT-based agents, OpenClaw, and others) at [SKILL.md](SKILL.md). The agent reads the workflow, runs the searches, calls `score.py`, and writes the briefing in your preferred layout.

Typical instruction to the agent:

> Follow the water-radar skill: read SKILL.md, run search.py, collect the results, score them, and give me the top 10 items with sources.

<a id="structure"></a>
## Project layout

```
water-radar/
├── SKILL.md                 agent skill definition (workflow + rules)
├── profile.yaml             queries, keywords, weights, threshold
├── scripts/
│   ├── setup.sh             venv + dependencies
│   ├── search.py            task builder and optional direct mode
│   └── score.py             five-dimension scoring and filtering
├── profiles/water-full.yaml full configuration reference
├── examples/sample-output.md  example briefing
├── tests/                   unit tests for the scoring engine
├── .github/workflows/ci.yml CI: unit tests on Python 3.9–3.13
├── docs/images/             pipeline diagram
├── requirements.txt
└── LICENSE                  MIT
```

<a id="limits"></a>
## Known limits

- The repository does not bundle a scraper: collection needs your agent or Firecrawl
- Scoring is keyword- and regex-based, tuned for Chinese water-industry wording; other languages or verticals need their own `keywords` and query sets
- There is no automatic cross-source deduplication, so the same story from two outlets can appear twice; pass `--dedupe` to `score.py` to collapse items sharing a normalized URL (or title when the URL is missing)
- Recency relies on the `date` field you supply; missing dates fall back to low recency scores
- `--direct` mode requires the optional `firecrawl` Python package (not in requirements.txt) and a `FIRECRAWL_API_KEY`

<a id="faq"></a>
## FAQ

**Q: Do I need a paid API to use it?**
No. Task generation and scoring are local and need no key. Only `search.py --direct` calls Firecrawl, and it is optional.

**Q: What does it actually output?**
A JSON array of scored items (with per-dimension breakdowns) and, from that, a Markdown briefing. See the [example](examples/sample-output.md).

**Q: Can I use it for another industry?**
Yes — replace the queries and `keywords` in `profile.yaml`. The scoring dimensions are generic; only the vocabulary lists are water-specific.

**Q: Why did my item score below 60?**
Check the per-dimension breakdown in the output. The usual causes are an old date, no amount or entity, or a headline with no action verb (招标/政策/签约).

**Q: Does it store or send my data anywhere?**
No. Both scripts run locally; the only outbound traffic is the search step that you (or your agent) control.

**Q: How often should I run it?**
Daily works well for a briefing; the recency weights assume you do not re-score week-old items.

<a id="license"></a>
## License

[MIT](LICENSE) — use it, fork it, adapt the queries to your own patch of the industry.
