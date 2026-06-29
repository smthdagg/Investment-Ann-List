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

**Investment-Ann-List** covers 100+ authoritative sources across 12 investment sectors, plus listed company announcements from Shanghai, Shenzhen & Hong Kong exchanges. It calls your own LLM to distill each sector's latest news into daily Chinese key points, and performs NLP scoring on exchange announcements — all presented in a single local browser dashboard.

### Key Features

| Feature | Description |
|---------|-------------|
| **📰 News Dashboard** | 12 sectors, 108 sources, AI-generated daily point |
| **📋 Announcements** | SH/SZ/HK exchange announcements with NLP scoring |
| **🔬 NLP Analysis** | Score 1-10, 10 categories, 🟢/🔴/🟡 sentiment |
| **🔥 Hot Tags** | Score ≥ 7 auto-tagged, aggregated overview |
| **🚫 Smart Filter** | Score < 5 auto-discarded |
| **📥 PDF Export** | One-click comprehensive report export |
| **🔒 Fully Local** | No cloud, no account, no tracking |

## Quick Start

**Requirements**: Python 3.7+ (stdlib only, **no pip install**) + an LLM.

```bash
git clone https://github.com/smthdagg/Investment-Ann-List.git
cd Investment-Ann-List

python3 server.py
open http://localhost:8793
# Click the ⟳ buttons to fetch news & announcements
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

## Announcement Data Sources

| Exchange | Source | Method |
|----------|--------|--------|
| **Shanghai** | cninfo.com.cn | HTTP POST API |
| **Shenzhen** | cninfo.com.cn | HTTP POST API |
| **Hong Kong** | HKEXnews | HTML page parsing |

## Credits

The news module is based on [simonlin1212/investment-news](https://github.com/simonlin1212/investment-news) — an excellent local AI news dashboard. On top of that, this project adds SH/SZ/HK exchange announcement scraping, NLP scoring, and hot announcement analysis.

Thanks to the original author for the great idea and open-source spirit.

## License

[MIT](LICENSE)
