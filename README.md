# Investment-Ann-List · 热点新闻及重要公告

**中文** · [English](README.en.md)

<p align="center">
  <b>AI 驱动的投资资讯看板 —— 12 大赛道新闻 + 沪深港三所焦点公告 + NLP 智能评分，零第三方依赖。</b><br>
  AI-powered investment dashboard — 12-sector news + SH/SZ/HK exchange key announcements + NLP scoring, zero external dependencies.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-blue.svg" alt="version 2.0.0">
  <img src="https://img.shields.io/badge/python-3.7+-blue.svg" alt="Python 3.7+">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT">
  <img src="https://img.shields.io/badge/赛道-12_大投资方向-orange.svg" alt="12 sectors">
  <img src="https://img.shields.io/badge/交易所-沪深港三所-red.svg" alt="3 exchanges">
  <img src="https://img.shields.io/badge/依赖-纯标准库-lightgrey.svg" alt="stdlib">
</p>

---

## 这是什么

**Investment-Ann-List** 覆盖全球 100+ 权威信息源和 12 大投资赛道，同时整合沪市、深市、港交所三大交易所的上市公司公告，调用你自己的大模型，将各赛道最新动向每日提炼为中文「今日要点」，对公告进行 NLP 情感分析与重要性评分，统一呈现在一个本地浏览器看板中。

区别于信息过载的新闻聚合器，其核心在于 **由 AI 完成阅读与提炼**：
- **📰 新闻**：每个赛道置顶 3–5 条中文「今日要点」，跨源聚合去重，双语呈现，并可下钻至原文核实
- **📋 公告**：自动抓取沪深港三所公告，LLM 评分（1-10 分）、10 类自动分类、🟢/🔴/🟡 情感标注，score ≥ 7 标为热点🔥，score < 5 自动过滤
- **🔒 本地运行**：抓取与呈现均在本地完成，纯 Python 标准库，零第三方依赖，数据全程留存本机

> 📊 **本工具呈现行业动向与公告信息，不构成投资建议。** Industry trends & announcements, **not financial advice**.

## ✨ 能力

| 能力 | 说明 |
|---|---|
| **📰 新闻总看板** | 12 赛道、108 个信息源，AI 提炼每日中文要点 |
| **📋 公告总看板** | 沪深港三所公告 + NLP 评分 + 情感/分类 |
| **🔬 NLP 分析** | 重要性 1-10 分、10 类分类、🟢/🔴/🟡 情感标签 |
| **🔥 热点公告** | score ≥ 7 自动标热点，聚合展示 |
| **🚫 智能过滤** | score < 5 自动丢弃，只留重要信息 |
| **📄 原文链接** | PDF 下载 + 交易所详情页一键跳转 |
| **🔄 增量抓取** | 仅拉取上次刷新后的新公告，自动去重 |
| **📥 PDF 导出** | 一键导出综合报告（新闻要点 + 热点公告） |
| **🔁 引擎可选** | 本机 Claude CLI（$0）或任意 API |
| **本地运行** | 无数据库、无托管、无账号、无追踪 |

## 📸 截图

![dashboard](docs/screenshot.png)

## 🚀 快速开始

**环境**：Python 3.7+（标准库即可，**无需安装任何第三方包**）+ 一个大模型（下方二选一）。

```bash
git clone https://github.com/smthdagg/Investment-Ann-List.git
cd Investment-Ann-List

# 1) 配置大模型(见下方)
python3 server.py            # 默认端口 8793，保持运行
open http://localhost:8793   # 打开看板
# 点击左上角 ⟳ 新闻 / ⟳ 公告 按钮刷新数据
```

## 🤖 配置大模型

编辑 `llm.config.json`：

| provider | 说明 | 成本 |
|---|---|---|
| **`claude-cli`** | 本机 Claude Code 订阅 | **$0** |
| **`api`** | 任意 OpenAI 兼容 API | 按量计费 |

```jsonc
{ "provider": "api",
  "api": { "base_url": "https://api.deepseek.com", "api_key": "sk-...", "model": "deepseek-v4-flash" } }
```

> 支持的服务商：DeepSeek · OpenAI · 通义千问 · 智谱 GLM · MiniMax · 硅基流动 · OpenRouter · Claude CLI

> 💡 `api_key` 可留空，通过环境变量 `LLM_API_KEY` 传入更安全。

## ⚙️ 技术架构

```
sources.json  (108 个 RSS 源 / 12 赛道)
       │
       ▼  scripts/fetch.py          新闻抓取 + 合规过滤
  data.js                           原始新闻条目
       │
       ▼  scripts/digest.py         LLM → 今日要点 + 翻译
  data.js (含 AI 要点)
       
llm.config.json ──→ scripts/fetch_announcements.py  (cninfo + HKEXnews 抓取公告)
                        │
                        ▼  scripts/digest_announcements.py  (LLM → NLP 评分)
                   data_announcements.js
                        │
                        ▼  index.html  浏览器看板(新闻 + 公告 + 后台管理 + PDF导出)
                   server.py：本地服务 + 刷新 API
```

全流程纯 Python 标准库 + 一个大模型，无数据库、无 RSSHub、无托管服务。

## 🌐 覆盖赛道

12 大赛道、108 个精选源：

- **AI/大模型**：OpenAI · Hugging Face · 量子位 · 机器之心 · MIT Tech Review
- **半导体/芯片**：DIGITIMES · SemiAnalysis · IEEE Spectrum · EE Times
- **机器人 / 汽车 / 能源**：The Robot Report · Electrek · CleanTechnica
- **生物医药 / 航天 / 安全**：STAT · SpaceNews · Krebs on Security
- **科技 / 财经**：TechCrunch · The Verge · 虎嗅 · 36氪 · FT · CNBC · 华尔街见闻

## 📋 公告数据源

| 交易所 | 数据源 | 方式 |
|--------|--------|------|
| **上海** | 巨潮资讯网 cninfo | HTTP POST API |
| **深圳** | 巨潮资讯网 cninfo | HTTP POST API |
| **香港** | HKEX 披露易 | HTML 页面解析 |

## 🗂️ 项目结构

```
Investment-Ann-List/
├── index.html                浏览器看板
├── server.py                 本地服务 + API
├── llm.config.json           大模型配置
├── sources.json              108 个 RSS 源
├── scripts/
│   ├── fetch.py              新闻 RSS 抓取
│   ├── digest.py             新闻 AI 要点
│   ├── fetch_announcements.py  公告抓取
│   ├── digest_announcements.py 公告 NLP 分析
│   └── llm.py                统一 LLM 调用
└── docs/screenshot.png
```

## 🙏 致谢

本项目的新闻模块源自 [simonlin1212/investment-news](https://github.com/simonlin1212/investment-news) —— 一个优秀的本地 AI 投资资讯看板。在此基础之上，新增了沪深港三所上市公司公告抓取、NLP 评分与热点分析等功能。

感谢原作者的出色创意与开源精神。

## 📄 License

[MIT](LICENSE)
