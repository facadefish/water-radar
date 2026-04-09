---
name: water-radar
description: |
  智慧水务行业商机雷达。每天自动搜集水务行业新闻，通过5维评分引擎筛选出可行动的商机信号。
  当用户提到以下任何场景时立即触发：水务简报、水务日报、水务新闻、智慧水务、水利政策、水务招标、
  water briefing、water news、water radar、smart water。
  也适用于：配置水务搜索规则、调整评分权重、导出水务行业数据集、设置每日自动采集。
  English: A daily intelligence radar for water industry business opportunities with
  automated search, 5-dimension scoring, and noise filtering.
---

# 🌊 Water Radar — Smart Water Intelligence Briefing

An end-to-end pipeline for identifying high-value business signals in the water (水务) industry.

**What it does:**
1. Searches across policy, industry, and procurement sources
2. Scores each news item on 5 dimensions (total 100 points)
3. Filters out noise and low-signal items (threshold: 60 points)
4. Outputs a clean, scored JSON for AI agent to format into a briefing

## Installation

```bash
git clone <repository-url>
cd water-radar
./scripts/setup.sh
```

Requires Python 3.9+. Dependencies: pyyaml, requests, python-dateutil.

## Usage

### Full Pipeline (Search → Score)

```bash
# Direct mode (requires FIRECRAWL_API_KEY)
./venv/bin/python3 scripts/search.py --direct 2>/dev/null | ./venv/bin/python3 scripts/score.py

# Agent mode (outputs search task list for AI to execute)
./venv/bin/python3 scripts/search.py
# Agent executes the searches, collects results as JSON, then:
./venv/bin/python3 scripts/score.py < results.json
```

### Score Only (if you already have news data)

```bash
cat my_news.json | ./venv/bin/python3 scripts/score.py
```

Input format (JSON array):
```json
[
  {
    "title": "XX市智慧水务平台中标公告",
    "summary": "项目金额3200万元...",
    "url": "https://...",
    "source": "industry",
    "date": "2026-04-09T10:00:00+08:00"
  }
]
```

Output: scored and filtered JSON array with `score` and `score_breakdown` per item.

## Scoring Dimensions

| Dimension | Weight | What it measures |
|-----------|--------|-----------------|
| 行动性 Actionability | 30% | Tender/Policy/Partnership/Funding keywords |
| 信号强度 Signal Strength | 25% | Amounts, standard IDs, breakthrough terms |
| 时效性 Recency | 20% | Time decay (<24h=full, <48h=70%, <7d=40%) |
| 可验证性 Verifiability | 15% | Amounts, entities, document IDs, URLs |
| 领域匹配 Domain Match | 10% | Core water industry keyword hits |

Items scoring ≥ 60 pass the filter. Noise (recruitment, ads, exhibitions) is auto-excluded.

## Configuration

Edit `profile.yaml` to customize:
- **sources**: Search queries grouped by policy/industry/procurement layers
- **keywords**: Core domain terms for matching score
- **scoring.threshold**: Minimum score to include (default: 60)
- **sections**: How to organize results into briefing sections
- **noise_patterns**: Regex patterns for auto-exclusion

See `profiles/water-full.yaml` for extended defaults with all options documented.

## Project Structure

```
water-radar/
├── SKILL.md              ← This file
├── profile.yaml          ← Main config (sources, keywords, scoring)
├── scripts/
│   ├── setup.sh          ← One-command environment setup
│   ├── search.py         ← Search orchestrator (agent or direct mode)
│   └── score.py          ← 5-dimension scoring engine
├── profiles/
│   └── water-full.yaml   ← Extended config reference
├── examples/
│   └── sample-output.md  ← Real output example
└── requirements.txt
```

## AI Agent's Role

The scoring engine handles deterministic filtering. The AI agent handles:
1. **Search execution** (in agent mode) — run the queries from `search.py` output
2. **Content understanding** — interpret what each scored item means for the user
3. **Briefing formatting** — organize scored items into sections, add analysis
4. **Delivery** — send to the user's preferred channel (Feishu/Slack/Email/etc.)
