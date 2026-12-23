<h1 align="center">Water Radar · 水务雷达</h1>

<p align="center"><strong>把每天的水务行业信息洪流，压成一份“值得动手”的短简报。</strong><br/>
一个开放的 Agent Skill：按配置搜索、五维加权打分、只留下真正要跟进的信号。</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="SKILL.md">SKILL.md</a> ·
  <a href="examples/sample-output.md">示例简报</a> ·
  <a href="#faq">常见问题</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2f6f4e?style=flat-square"></a>
  <a href="https://github.com/facadefish/water-radar/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/facadefish/water-radar/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="#quickstart"><img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square"></a>
  <a href="#skill"><img alt="Agent skill" src="https://img.shields.io/badge/AI%20agent-skill-6b46c1?style=flat-square"></a>
  <a href="#faq"><img alt="无需 API Key" src="https://img.shields.io/badge/%E6%89%93%E5%88%86-%E6%97%A0%E9%9C%80%20API%20Key-0f766e?style=flat-square"></a>
  <a href="#quickstart"><img alt="输出" src="https://img.shields.io/badge/%E8%BE%93%E5%87%BA-JSON%20%2B%20Markdown-475569?style=flat-square"></a>
</p>

![Water Radar 流程](docs/images/water-radar-flow.svg)

<a id="toc"></a>
## 目录

| 先看这里 | 怎么运转 | 参考 |
|---|---|---|
| [为什么用它](#why) | [处理流程](#pipeline) | [评分模型](#scoring) |
| [快速开始](#quickstart) | [配置](#config) | [当作 Agent Skill 用](#skill) |
| [常见问题](#faq) | [目录结构](#structure) | [已知限制](#limits) |

<a id="why"></a>
## 为什么用它

水务的信息流是混在一起的：政策通知、招标公告、中标结果、试点进展、融资消息，还夹着会议广告和招聘。人工读每天要一小时，关键词提醒又会漏掉一半真正有用的东西。

Water Radar 用一套透明、可调的评分来收窄信息面，而不是黑箱推荐：

- **先看行动性**——招标、中标、政策、签约排在评论之前
- **硬信号加分**——金额、标准号、文件编号、具名主体
- **时效衰减**——24 小时内满分，48 小时 70%，一周 40%
- **可验证性**——有金额、主体、编号和链接的条目得分更高
- **噪声直接剔除**——招聘、广告、展会不是降权，而是排除
- **没有 API Key、没有数据库、没有服务**——两个 Python 脚本 + 一份你自己的 YAML

<a id="pipeline"></a>
## 处理流程

1. `profile.yaml` 定义搜索查询（按来源分层）、核心关键词与评分权重
2. `scripts/search.py` 生成结构化搜索任务（JSON）；`--direct` 模式下直接调用 Firecrawl
3. 由你的 Agent（或 Firecrawl）执行搜索，把结果存成 `raw_news.json`
4. `scripts/score.py` 按五维打分、剔除噪声、按阈值过滤并按分数排序
5. 留下的条目整理成 Markdown 简报（也可以保留 JSON 接入自己的流程）

<a id="quickstart"></a>
## 快速开始

```bash
git clone https://github.com/facadefish/water-radar.git
cd water-radar
./scripts/setup.sh          # 创建 venv/ 并安装依赖
source venv/bin/activate
```

生成搜索任务：

```bash
python3 scripts/search.py > tasks.json
```

让 Agent 或任意搜索工具执行任务，把结果整理成 `raw_news.json`：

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

然后打分、过滤：

```bash
python3 scripts/score.py raw_news.json > scored_news.json
# 或：cat raw_news.json | python3 scripts/score.py > scored_news.json
```

常用参数：`--threshold N` 临时覆盖配置阈值，`--dedupe` 合并重复的 URL 或标题，`--stats` 在 stderr 输出一行统计。

如果你有 Firecrawl Key，可以一步搜索并采集：

```bash
export FIRECRAWL_API_KEY=...
python3 scripts/search.py --direct 2>/dev/null | python3 scripts/score.py > scored_news.json
```

最终简报的完整示例见 [examples/sample-output.md](examples/sample-output.md)。

跑单元测试（不需要任何 Key）：

```bash
python3 -m unittest discover -s tests -v
```

<a id="scoring"></a>
## 评分模型

每条内容满分 100：

| 维度 | 权重 | 得分点 |
|---|---|---|
| 行动性 | 30% | 招标/中标/成交（30）、政策/标准（25）、签约/合作/落地（20）、融资/资金/投资（15） |
| 信号强度 | 25% | 金额、标准号与专利号、突破性词汇、证券相关提及 |
| 时效性 | 20% | ≤24 小时满分，≤48 小时 70%，≤7 天 40%，更久逐步衰减 |
| 可验证性 | 15% | 具体金额、具名主体、文件编号、可访问 URL |
| 领域匹配 | 10% | 标题 + 摘要中命中的水务核心关键词数 |

**默认阈值 60**：超过即入选；招聘、广告、展会内容会被标记为噪声，不论分数直接排除。以上数值全部可在 `profile.yaml` 中调整。

<a id="config"></a>
## 配置

`profile.yaml` 是唯一的控制面：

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

`profiles/water-full.yaml` 列出了全部可选项，包括权重与来源分层。

<a id="skill"></a>
## 当作 Agent Skill 用

本仓库就是一个标准 Agent Skill：把支持 skill 格式的 Agent（Claude、GPT 系、OpenClaw 等）指向 [SKILL.md](SKILL.md)，它会读取工作流、执行搜索、调用 `score.py`，并按你的版式输出简报。

给 Agent 的典型指令：

> 按 water-radar 这个 skill 执行：读 SKILL.md，跑 search.py，采集结果并打分，然后给我今天最值得跟进的 10 条，附来源。

<a id="structure"></a>
## 目录结构

```
water-radar/
├── SKILL.md                 Agent Skill 定义（工作流与规则）
├── profile.yaml             查询、关键词、权重、阈值
├── scripts/
│   ├── setup.sh             创建 venv 并装依赖
│   ├── search.py            任务生成 + 可选直连模式
│   └── score.py             五维评分与过滤
├── profiles/water-full.yaml 完整配置参考
├── examples/sample-output.md 简报示例
├── tests/                   评分引擎单元测试
├── .github/workflows/ci.yml CI：在 Python 3.9–3.13 上跑单元测试
├── docs/images/             流程示意图
├── requirements.txt
└── LICENSE                  MIT
```

<a id="limits"></a>
## 已知限制

- 仓库**不含采集器**：搜索要么由你的 Agent 执行，要么走 Firecrawl
- 评分基于关键词与正则，调校面向中文水务表述；换语言或换行业需要自己改 `keywords` 和查询
- 默认不做跨来源去重，同一件事被两家媒体转载会出现两次；给 `score.py` 加 `--dedupe` 可按规范化 URL（无 URL 时用标题）合并重复条目
- 时效性依赖你传入的 `date` 字段；缺失日期会按低时效计分
- `--direct` 依赖可选的 `firecrawl` Python 包（不在 requirements.txt 内）和 `FIRECRAWL_API_KEY`

<a id="faq"></a>
## 常见问题

**Q：需要付费 API 吗？**
不需要。任务生成与打分全在本地，不需要任何 Key；只有 `search.py --direct` 会调用 Firecrawl，且完全可选。

**Q：它到底输出什么？**
一份带各维度分数的 JSON 数组，以及由它整理的 Markdown 简报。见[示例](examples/sample-output.md)。

**Q：能换行业吗？**
可以。替换 `profile.yaml` 里的查询与 `keywords` 即可；打分维度是通用的，水务词汇表才是行业相关部分。

**Q：为什么我的条目没过 60 分？**
看输出里的逐维得分：最常见原因是日期太旧、没有金额或具名主体，或者标题里没有动作词（招标/政策/签约）。

**Q：数据会被上传吗？**
不会。两个脚本都在本地运行；唯一的对外流量是你（或 Agent）控制的搜索步骤。

**Q：多久跑一次合适？**
按天跑适合做晨报；时效权重假设你不会拿一周前的旧闻反复打分。

<a id="license"></a>
## License

[MIT](LICENSE)——拿去用、拿去改，把查询改成你自己的行业切口。
