# Investment-Ann-List · Hot News & Key Announcements

[中文](README.md) · **English**

<p align="center">
  <b>AI-powered investment dashboard — 12-sector news + SH/SZ/HK exchange key announcements + NLP scoring, zero external dependencies.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-blue.svg" alt="version 2.0.0">
  <img src="https://img.shields.io/badge/python-3.7+-blue.svg" alt="Python 3.7+">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT">
  <img src="https://img.shields.io/badge/dependencies-none-brightgreen.svg" alt="no deps">
</p>

---

## Overview

**Investment-Ann-List** is a locally-running investment dashboard that integrates **12-sector news aggregation** with **listed company announcements from Shanghai, Shenzhen & Hong Kong exchanges**, using LLM for AI-powered news summarization and NLP-based announcement scoring.

### Key Features

| Feature | Description |
|---------|-------------|
| **📰 News Dashboard** | 12 sectors, 108 sources, AI-generated daily key points |
| **📋 Announcements Board** | SH/SZ/HK exchange announcements with NLP scoring |
| **🔬 NLP Analysis** | Importance score (1-10), sentiment (🟢/🔴/🟡), 10 categories |
| **🔥 Hot Tags** | Score ≥ 7 auto-tagged as hot, aggregated overview |
| **📄 Original Docs** | PDF download + exchange detail page links |
| **🚫 Smart Filter** | Score < 5 auto-discarded |
| **🔄 Incremental Fetch** | Only fetches new announcements since last refresh |
| **📥 PDF Export** | One-click comprehensive report export |
| **🔒 Fully Local** | No cloud, no account, no tracking |

## Quick Start

**Requirements**: Python 3.7+ (stdlib only, **no pip install**) + an LLM (see config below).

```bash
git clone https://github.com/smthdagg/Investment-Ann-List.git
cd Investment-Ann-List

# 1) Configure LLM — edit llm.config.json
# 2) Start the dashboard server
python3 server.py
# 3) Open in browser
open http://localhost:8793
# 4) Click the ⟳ buttons to fetch data
```

## LLM Configuration

Edit `llm.config.json`:

| provider | Description | Cost |
|----------|-------------|------|
| **`claude-cli`** | Local Claude Code subscription | **$0** |
| **`api`** | Any OpenAI-compatible API | Pay-as-you-go |

```jsonc
{ "provider": "api",
  "api": { "base_url": "https://api.deepseek.com", "api_key": "sk-...", "model": "deepseek-v4-flash" } }
```

Supported providers: DeepSeek · OpenAI · Qwen · GLM · MiniMax · SiliconFlow · OpenRouter · Claude CLI

## Project Structure

```
Investment-Ann-List/
├── index.html                Browser dashboard (news + announcements + admin)
├── server.py                 Local server + API endpoints
├── llm.config.json           LLM configuration
├── sources.json              108 RSS source definitions
├── data.js                   News data (auto-generated)
├── data_announcements.js     Announcement data (auto-generated)
├── scripts/
│   ├── fetch.py              News RSS fetching
│   ├── digest.py             News AI summary generation
│   ├── fetch_announcements.py  Announcement fetching (cninfo + HKEXnews)
│   ├── digest_announcements.py Announcement NLP analysis
│   └── llm.py                Unified LLM interface
└── docs/
    └── screenshot.png
```

## Announcement Data Sources

| Exchange | Source | Method |
|----------|--------|--------|
| **Shanghai** | cninfo.com.cn | HTTP POST API |
| **Shenzhen** | cninfo.com.cn | HTTP POST API |
| **Hong Kong** | HKEXnews | HTML page parsing |

## License

[MIT](LICENSE)
