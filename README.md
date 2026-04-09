# 🌊 Water Radar

Automated intelligence gathering and signal scoring for the water (水务) industry.

## Installation

```bash
git clone https://github.com/facadefish/water-radar.git
cd water-radar
./scripts/setup.sh
```

Requires **Python 3.9+**. No API key required for scoring. For direct search mode, set `FIRECRAWL_API_KEY`.

## Quick Start

```bash
# Step 1: Generate search tasks
./venv/bin/python3 scripts/search.py

# Step 2: Execute searches manually or via AI agent, save results to raw_news.json

# Step 3: Score and filter
cat raw_news.json | ./venv/bin/python3 scripts/score.py > scored_news.json

# Or direct mode (needs FIRECRAWL_API_KEY):
./venv/bin/python3 scripts/search.py --direct 2>/dev/null | ./venv/bin/python3 scripts/score.py > scored_news.json
```

## How Scoring Works

Each news item is evaluated across 5 weighted dimensions (total 100 points):

| Dimension | Weight | Signals |
|-----------|--------|---------|
| Actionability | 30% | Tender/award keywords, policy, partnership, funding |
| Signal Strength | 25% | Monetary amounts, standard IDs, breakthrough terms |
| Recency | 20% | Time decay (<24h full, <48h 70%, <7d 40%) |
| Verifiability | 15% | Verifiable amounts, entities, document IDs, URLs |
| Domain Match | 10% | Core water industry keyword hit count |

**Threshold**: Items scoring ≥ 60 pass. Noise (recruitment, ads, exhibitions) is auto-excluded.

## Configuration

Edit `profile.yaml` to customize everything:

```yaml
# Search queries — grouped by source layer
sources:
  policy:
    queries: ["水利部 政策 标准 最新"]
  industry:
    queries: ["智慧水务 中标 招标 成交", "水务 AI 大模型 应用"]
  procurement:
    queries: ["智慧水务 采购 site:ccgp.gov.cn"]

# Scoring — adjust threshold and weights
scoring:
  threshold: 60

# Core keywords — for domain matching score
keywords:
  - "智慧水务"
  - "数字孪生"
  - "漏损控制"
```

See `profiles/water-full.yaml` for all available options.

## Use as an AI Agent Skill

This project follows the standard agent skill format. Point your agent (Claude, GPT, OpenClaw, etc.) to the `SKILL.md` file:

```
https://github.com/facadefish/water-radar/blob/main/SKILL.md
```

The agent reads SKILL.md to understand the workflow, then orchestrates search → score → format.

## Project Structure

```
water-radar/
├── SKILL.md              Agent skill definition
├── profile.yaml          Main config
├── scripts/
│   ├── setup.sh          Environment setup
│   ├── search.py         Search orchestrator
│   └── score.py          Scoring engine
├── profiles/
│   └── water-full.yaml   Extended config reference
├── examples/
│   └── sample-output.md  Sample output
├── requirements.txt
└── LICENSE               MIT
```

## License

MIT
