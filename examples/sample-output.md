# 智慧水务商机雷达 (Water Radar)

## 1. 运行流程 (Workflow)

1. **搜索阶段**: 执行 `python3 scripts/search.py` 获取行业最新资讯。
2. **评分阶段**: `cat results.json | python3 scripts/score.py` 对资讯进行多维打分。
3. **AI 总结**: 将高分结果交给 AI Agent，由其进行内容理解、深度解析与最终排版。

## 2. 评分逻辑 (Scoring Logic)

系统通过五个维度的加权计算得出总分（满分 100）：

| 维度 | 权重 | 核心逻辑 |
| :--- | :--- | :--- |
| **行动性 (Actionability)** | 30% | 关键词检测（招标、中标、政策、签约、资金等） |
| **信号强度 (Signal)** | 25% | 正则匹配金额、标准号、专利号、突破性词汇等 |
| **时效性 (Recency)** | 20% | 基于发布时间的衰减评分 |
| **可验证性 (Verifiability)** | 15% | 检查金额、实体名称、文档编号及链接完整性 |
| **领域匹配 (Domain)** | 10% | 核心行业关键词命中数 |

> **阈值提示**: 总分 $\ge$ 60 分将被标记为“高价值商机”。

## 3. 示例输出 (Sample Output)

### 原始数据输入
```json
[
  {
    "title": "某市水务工程招标公告",
    "summary": "关于建设XX污水处理厂的招标公告...",
    "url": "http://example.com/123",
    "source": "中国招标网",
    "date": "2024-04-09 10:00:00"
  }
]
```

### 评分后数据
```json
[
  {
    "title": "某市水务工程招标公告",
    "summary": "关于建设XX污水处理厂的招标公告...",
    "url": "http://example.com/123",
    "source": "中国招标网",
    "date": "2024-04-09 10:00:00",
    "score": 85,
    "score_breakdown": {
      "actionability": 30,
      "signal_strength": 15,
      "recency": 20,
      "verifiability": 10,
      "domain_match": 10
    }
  }
]
```
