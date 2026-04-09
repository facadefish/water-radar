# Water Radar 🌊

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Water Radar** is an AI agent skill that delivers a daily smart-water industry intelligence briefing — automatically scanning policy updates, procurement opportunities, tech trends, and market moves.

> Stop drowning in information. Get 3-8 actionable signals delivered daily.

## What you get

Every morning (or on-demand), your AI agent delivers a structured briefing like this:

```
🌊 智慧水务简报 2026-04-09

📜 政策动态
1. 水利部："十五五"一体化推进水利标准化
   2024-2025年已立项标准254项，完成777项评估
   [来源→](https://...)

💼 项目商机
1. 万州区旧城供水管网改造工程（三期）招标
   甲方：重庆长江水务 | 省级重点项目，公开招标中
   [详情→](https://...)

🔬 技术趋势
1. 威派格申请"大模型+水务工单智能体"专利
   公开号CN121787874A，LLM+水务运维
   [详情→](https://...)

📢 行业动态
1. 武汉水务集团100%股权整合完成
   [详情→](https://...)
```

## Quick Start

### 1. Install

```bash
# Clone
git clone https://github.com/mengjian-github/water-radar.git

# For Hermes / OpenClaw — copy to skills directory
cp -r water-radar/ ~/.hermes/skills/active/water-radar/

# For Claude / GPT / other agents — add SKILL.md to your system prompt
```

### 2. Configure

Edit `profile.yaml` to set your preferences:

```yaml
# Minimum project value to include (万元 / 10k CNY)
min_amount_wan: 100

# How many items per section (range)
policy_budget: [1, 2]
project_budget: [2, 3]
tech_budget: [1, 2]
industry_budget: [1, 3]

# Delivery channel (see Configuration section)
delivery:
  type: "markdown"   # markdown | lark | slack | telegram | email
```

### 3. Run

Tell your agent:

> "Generate today's water industry briefing"

Or set up a daily scheduled task.

## How it works

```
┌──────────────┐     ┌───────────────┐     ┌──────────────┐     ┌──────────────┐
│  3-Layer     │     │  5-Dimension  │     │  Section     │     │  Quality     │
│  Search      │────▶│  Scoring      │────▶│  Allocation  │────▶│  Gate        │
│              │     │  (0-100)      │     │  (4 sections)│     │  (5 checks)  │
└──────────────┘     └───────────────┘     └──────────────┘     └──────────────┘
```

### Search: 3 layers, 8 dimensions

| Layer | What it searches | Trust level |
|-------|-----------------|-------------|
| **Authoritative** | Government portals, ministry announcements | High (+20 bonus) |
| **Industry** | 8 keyword dimensions across news media | Neutral |
| **Verification** | Procurement platforms (CCGP, etc.) | Requires cross-check (-10) |

8 search dimensions: tenders/awards · digital twin · AI+water · supply/drainage/leakage · IT standards · business deals · open-source/IoT · international reference

### Scoring: 5 dimensions, weighted

| Dimension | Weight | What it measures |
|-----------|--------|------------------|
| **Actionability** | 30% | Can you act? (bid → can bid, policy → can prepare) |
| **Signal Strength** | 25% | How big? (budget, authority level, breakthrough) |
| **Timeliness** | 20% | Is the window still open? |
| **Verifiability** | 15% | Can you verify? (document ID, amount, entity name) |
| **Domain Match** | 10% | How relevant to smart water? |

**Threshold: 60/100** — anything below gets discarded.

Signal strength uses **anchor detection** — regex patterns that catch verifiable data points:

| Anchor | Example | Bonus |
|--------|---------|-------|
| Monetary amount | `200.84万元`, `213.99亿` | +15 |
| Standard ID | `SL/T865-2026`, `GB/T 50095` | +20 |
| Patent number | `CN121787874A` | +15 |
| Breakthrough word | `首个`, `唯一`, `首次`, `最大` | +20 |
| Stock code | `(600168.SH)` | +10 |

### Quality gate (always enforced)

Before delivery, every item must pass:
- ✅ Has at least one verifiable anchor
- ✅ Meets the scoring threshold (no padding)
- ✅ Link is valid and clickable
- ✅ Not a duplicate of another item
- ✅ Sourced from real search results (no hallucination)

## Configuration

### `profile.yaml` — Full reference

```yaml
# ── Search Sources ──────────────────────────────────
sources:
  policy_queries:        # Layer 1: Government/authority
    - "水利部 政策 标准 最新"
    - "住建部 供水 排水 政策"
    time_range: "week"   # Past 7 days

  industry_queries:      # Layer 2: Industry breadth
    - "智慧水务 中标 招标 成交"
    - "智慧水务 数字孪生 平台 项目"
    - "水务 AI 大模型 应用"
    - "供水 排水 漏损 智能化"
    - "水利部 信息化 标准 规范"
    - "水务公司 融资 合作 签约"
    - "智慧水务 开源 鸿蒙 物联网"
    - "water smart meter leak detection"
    time_range: "week"

  procurement_queries:   # Layer 3: Cross-verification
    - "智慧水务 采购 site:ccgp.gov.cn"
    - "水务 招标 site:bidcenter.com.cn"
    time_range: "week"

# ── Scoring ─────────────────────────────────────────
scoring:
  threshold: 60          # Minimum score to include
  # Weights: Actionability 0.30 | Signal 0.25 | Time 0.20 | Verify 0.15 | Match 0.10

# ── Section Budgets ─────────────────────────────────
sections:
  policy_budget: [1, 2]       # 📜 Policy Dynamics
  project_budget: [2, 3]      # 💼 Project Opportunities
  tech_budget: [1, 2]         # 🔬 Tech Trends
  industry_budget: [1, 3]     # 📢 Industry News

  min_amount_wan: 100   # Minimum project value (万元)

# ── Trend Detection ─────────────────────────────────
trends:
  threshold: 2           # 2 related items = trend signal
  bonus: 15              # Extra score for trend items

# ── Noise Filter ────────────────────────────────────
noise:
  - "招聘|培训|展会|广告|推广|赞助"

# ── Output ──────────────────────────────────────────
output:
  title: "🌊 智慧水务简报 {date}"
  footer: "Water Radar · Auto-generated"
  save_path: "./output/water-briefing-{date}.md"

  # Delivery — choose one and configure
  delivery:
    type: "markdown"     # markdown | lark | slack | telegram | email
    # lark:
    #   app_id: "YOUR_APP_ID"
    #   user_id: "YOUR_USER_ID"
    # slack:
    #   webhook: "YOUR_WEBHOOK_URL"
    # telegram:
    #   bot_token: "YOUR_BOT_TOKEN"
    #   chat_id: "YOUR_CHAT_ID"
    # email:
    #   to: "your@email.com"
```

## Project Structure

```
water-radar/
├── README.md              # This file
├── SKILL.md               # Agent skill definition
├── LICENSE                # MIT
├── profile.yaml           # Configuration (edit this)
├── profiles/
│   └── water-full.yaml    # Full water profile with all defaults
└── examples/
    └── sample-output.md   # Real briefing example
```

## Compatibility

Works with any AI agent that supports:
- **Web search** (to gather information)
- **File write** (to save output)
- **Message send** (to deliver briefing)

Tested with: Hermes, Claude, GPT, OpenClaw, LangChain agents.

## Contributing

- Bug reports and PRs welcome
- New industry profiles → new repo (this one is water-specific)
- Keep the scoring system consistent

## License

MIT
