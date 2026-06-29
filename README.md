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

**Investment-Ann-List** 是一个本地运行的投资资讯看板，整合 **12 大赛道新闻** 与 **沪深港三所上市公司公告**，通过 LLM 自动提炼新闻「今日要点」、对公告进行 NLP 情感分析与重要性评分。

区别于传统聚合器，其核心在于 **AI 驱动的内容提炼**：
- **新闻**：每个赛道置顶 3–5 条 AI 生成的「今日要点」，跨源聚合，双语呈现
- **公告**：自动抓取沪市/深市/港股公告，LLM 评分（1-10 分）、分类、情感标注，score < 5 自动过滤
- **零依赖**：纯 Python 标准库，无需安装任何第三方包

> 📊 **本工具呈现行业动向与公告信息，并非投资建议。** Industry trends & announcements, **not financial advice**.

## 能力一览

| 能力 | 说明 |
|------|------|
| **📰 新闻总看板** | 12 赛道、108 个信息源，AI 提炼每日要点 |
| **📋 公告总看板** | 沪深港三所公告抓取 + NLP 评分 + 情感分类 |
| **🔬 NLP 分析** | 重要性评分 1-10、情感标签(🟢/🔴/🟡)、10 类自动分类 |
| **🔥 热点标记** | score ≥ 7 自动标记热点，总看板聚合展示 |
| **📄 公告原文** | PDF 下载 + 巨潮资讯网详情页链接 |
| **🚫 智能过滤** | 公告 score < 5 自动丢弃，只展示重要信息 |
| **🔄 增量抓取** | 仅拉取上次刷新后的新公告，自动去重 |
| **📥 PDF 导出** | 一键导出综合报告 |
| **🎯 引擎可选** | Claude CLI（$0）或任意 OpenAI 兼容 API |
| **🔒 本地运行** | 数据全程留存本机，无账号、无托管 |

## 截图

![dashboard](docs/screenshot.png)

## 快速开始

**环境**：Python 3.7+（标准库即可，无需安装任何第三方包）+ 一个大模型。

```bash
git clone https://github.com/smthdagg/Investment-Ann-List.git
cd Investment-Ann-List

# 1) 配置大模型 — 编辑 llm.config.json（见下方说明）
# 2) 启动看板
python3 server.py
# 3) 打开浏览器
open http://localhost:8793
# 4) 点击 ⟳ 新闻 / ⟳ 公告 按钮刷新数据
```

## 大模型配置

编辑 `llm.config.json`：

| provider | 说明 | 成本 |
|----------|------|------|
| **`claude-cli`** | 本机 Claude Code 订阅 | **$0** |
| **`api`** | 任意 OpenAI 兼容 API | 按量计费 |

```jsonc
{ "provider": "api",
  "api": { "base_url": "https://api.deepseek.com", "api_key": "sk-...", "model": "deepseek-v4-flash" } }
```

> 支持的服务商：DeepSeek · OpenAI · 通义千问 · 智谱 GLM · MiniMax · 硅基流动 · OpenRouter · Claude CLI

## 项目结构

```
Investment-Ann-List/
├── index.html                浏览器看板（新闻 + 公告 + 后台管理）
├── server.py                 本地服务 + API 端点
├── llm.config.json           大模型配置
├── sources.json              108 个 RSS 信息源配置
├── data.js                   新闻数据（自动生成）
├── data_announcements.js     公告数据（自动生成）
├── scripts/
│   ├── fetch.py              新闻 RSS 抓取
│   ├── digest.py             新闻 AI 要点生成
│   ├── fetch_announcements.py  公告抓取（cninfo + HKEXnews）
│   ├── digest_announcements.py 公告 NLP 分析
│   └── llm.py                统一大模型调用
└── docs/
    └── screenshot.png
```

## 公告数据源

| 交易所 | 数据源 | 方式 |
|--------|--------|------|
| **上海** | 巨潮资讯网 cninfo | HTTP POST API |
| **深圳** | 巨潮资讯网 cninfo | HTTP POST API |
| **香港** | HKEX 披露易 | HTML 页面解析 |

## License

[MIT](LICENSE)
