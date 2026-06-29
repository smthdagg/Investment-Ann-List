# Investment News — 后台管理 & 总看板设计文档

> 日期: 2026-06-29
> 项目: [investment-news](https://github.com/simonlin1212/investment-news)

## 概述

在现有投资资讯看板（单页 HTML + Python 后端）基础上新增三个功能模块：

1. **总看板** — 聚合所有赛道的 AI 今日要点
2. **数据源管理** — 通过界面增删改 RSS 数据源
3. **LLM 管理** — 通过界面切换 LLM 服务商和配置

## 架构方案

采用 **hash 路由 SPA** 方案，在现有 `index.html` 单页应用基础上扩展：

| 路由 | 视图 | 说明 |
|------|------|------|
| `#/overview` | 总看板 | 默认首页，展示所有赛道今日要点 |
| `#/sector/:key` | 赛道详情 | 原有赛道页面，如 `#/sector/ai` |
| `#/admin` | 后台管理 | 含数据源管理 + LLM 管理两个 Tab |

## 侧边栏调整

```
┌─────────────────────┐
│  ▲ 投资资讯    [⟳]  │  ← brand 区域（不变）
├─────────────────────┤
│  ● 总看板            │  ← 新增，导航区顶部
│                     │
│  ● AI / 大模型   12  │
│  ● 半导体 / 芯片   8  │
│  ● ...               │  ← 原有赛道列表（不变）
│                     │
│  ⚙ 后台管理          │  ← 新增，footer 上方
├─────────────────────┤
│  113 个源 · 12 赛道  │
│  本地运行 · 你的 AI   │
└─────────────────────┘
```

- 总看板固定在导航区最顶部，带专属图标
- 后台管理放在底部、footer 上方，带 ⚙ 图标
- 激活状态高亮逻辑复用现有机制

## 总看板（#/overview）

### 页面结构

```
┌─ 总看板 ──────────────────────────────────────┐
│  ● 总看板                                       │
│  共 113 个信息源 · 12 赛道 · AI 今日要点汇总      │
├───────────────────────────────────────────────┤
│                                               │
│  ┌─ AI / 大模型 ────────────────────────────┐  │
│  │ ✦ AI 今日要点                             │  │
│  │  ○ OpenAI 发布 GPT-5...             ↗     │  │
│  │  ○ DeepSeek V4 Flash 发布...       ↗     │  │
│  │  [查看全部 AI / 大模型 →]                 │  │
│  ├───────────────────────────────────────────┤  │
│  │ ✦ 半导体 / 芯片 今日要点                    │  │
│  │  ○ TSMC 3nm 产能提升...            ↗      │  │
│  │  [查看全部 半导体 / 芯片 →]               │  │
│  ├───────────────────────────────────────────┤  │
│  │ ...（每个赛道一张卡片，按 sources.json 顺序）│  │
│  └───────────────────────────────────────────┘  │
└───────────────────────────────────────────────┘
```

### 关键设计

- **数据来源**：直接读取 `data.js` 中每个 industry 已有 `points[]` 字段，无需额外抓取
- **卡片样式**：复用现有 `digest` 卡片样式，每个赛道一张
- **"查看全部 →"**：点击跳转到 `#/sector/{key}` 查看完整新闻列表
- **无要点降级**：若某赛道 `points[]` 为空，显示"暂无今日要点"
- **排列顺序**：沿用 `sources.json` 中 industries 的顺序

## 数据源管理（#/admin 的「数据源管理」Tab）

### 页面结构

**① 添加新数据源**

```
名称    [___________________________]
赛道    [AI / 大模型 ▼]
类型    [rss]（固定，仅支持 RSS）
URL     [___________________________]
[取消]  [添加 ✓]
```

- 赛道下拉使用 sources.json 中的 industries 列表
- 点击"添加"后立即 POST 保存到 `sources.json`，然后刷新列表

**② 按赛道分组展示**

```
┌─ AI / 大模型 (12 个源) ───────────────────────┐
│  OpenAI         rss  https://openai.com/...  ✏️ 🗑 │
│  Google Research rss  https://research...    ✏️ 🗑 │
│  ...                                            │
├─────────────────────────────────────────────────┤
│ 半导体 / 芯片 (7 个源)                            │
│  ...                                             │
└─────────────────────────────────────────────────┘
```

- 每个赛道可折叠展开（默认展开首赛道）
- 每条源显示：名称、类型（固定 rss）、URL
- ✏️ 编辑 → 行内编辑模式（名称、URL 可编辑）
- 🗑 删除 → 确认弹窗后删除

### 后端 API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/sources` | 读取 `sources.json` 返回完整 JSON |
| POST | `/api/sources` | 接收 JSON body，覆盖写入 `sources.json` |

- 前端每次增/删/改操作后，立即 POST 完整 `sources.json` 到服务端
- 服务端校验 JSON 合法性后写盘，返回 200

## LLM 管理（#/admin 的「LLM 管理」Tab）

### 页面结构

```
LLM 服务商
┌─────────────────────────────────────────────┐
│ ● DeepSeek          (当前)                  │
│ ○ OpenAI                                    │
│ ○ 通义千问 (Qwen)                           │
│ ○ 智谱 (GLM)                                │
│ ○ MiniMax                                   │
│ ○ 硅基流动 (SiliconFlow)                    │
│ ○ OpenRouter                                │
│ ○ Claude CLI (本机订阅，零成本)              │
└─────────────────────────────────────────────┘

API Key  [________________________________]

模型
┌─────────────────────────────────────────────┐
│ deepseek-v4-flash                      ▼    │
│ deepseek-v4-flash  (推荐，默认)              │
│ deepseek-v4-pro    (高性能推理)              │
└─────────────────────────────────────────────┘

[保存配置 ✓]
```

### 内置预配置

| 服务商 | base_url | 推荐模型 |
|--------|----------|---------|
| **DeepSeek** | `https://api.deepseek.com` | `deepseek-v4-flash`, `deepseek-v4-pro` |
| **OpenAI** | `https://api.openai.com/v1` | `gpt-4.1`, `gpt-4.1-mini`, `gpt-4.1-nano`, `gpt-4o`, `o3`, `o4-mini`, `gpt-5` |
| **通义千问 (Qwen)** | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen3.5-plus`, `qwen3.5-flash`, `qwen3-max`, `qwen-plus`, `qwen-flash` |
| **智谱 (GLM)** | `https://open.bigmodel.cn/api/paas/v4` | `glm-5.2`, `glm-5.1`, `glm-5`, `glm-4.7` |
| **MiniMax** | `https://api.minimaxi.com/v1` | `MiniMax-M3`, `MiniMax-M2.7`, `MiniMax-M2.5` |
| **硅基流动 (SiliconFlow)** | `https://api.siliconflow.cn/v1` | `deepseek-v4-flash`, `Qwen3.5-397B-A17B`, `GLM-5`, `Kimi-K2.5`, `MiniMax-M3`, `Step-3.5-Flash` |
| **OpenRouter** | `https://openrouter.ai/api/v1` | `deepseek/deepseek-v4-flash`, `openai/gpt-4.1`, `openai/gpt-5.5`, `anthropic/claude-sonnet-4.6`, `anthropic/claude-opus-4.8`, `google/gemini-3-flash-preview` |
| **Claude CLI** | 本地订阅，无需 key/url/model | — |

### 交互逻辑

1. 选择服务商 → 自动更新 base_url（隐藏）和模型下拉列表
2. 填 API Key
3. 选择模型
4. 点击保存 → POST `/api/llm-config` → 写入 `llm.config.json`
5. Claude CLI 选项隐藏 API Key 和模型选择，显示检测状态

### 后端 API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/llm-config` | 读取 `llm.config.json` 返回 |
| POST | `/api/llm-config` | 接收 JSON body，写入 `llm.config.json` |
| GET | `/api/check-claude` | 检测本机 claude CLI（返回 `{found: bool, path?: string}`） |

## 服务端改动（server.py）

在现有 `server.py` 基础上新增路由：

| 方法 | 路径 | handler |
|------|------|---------|
| GET | `/api/sources` | 读 `sources.json` |
| POST | `/api/sources` | 写 `sources.json` |
| GET | `/api/llm-config` | 读 `llm.config.json` |
| POST | `/api/llm-config` | 写 `llm.config.json` |
| GET | `/api/check-claude` | 检测 claude CLI |
| POST | `/api/refresh` | 已有，不变 |

所有写操作返回 `{"ok": true}` 或 `{"ok": false, "error": "..."}`。

## 需修改的文件

| 文件 | 改动 |
|------|------|
| `index.html` | 增加 hash 路由、总看板视图、后台管理视图（数据源管理 + LLM 管理 Tab） |
| `server.py` | 新增 5 个 API handler |

## 不变的部分

- `scripts/fetch.py` — 不变
- `scripts/digest.py` — 不变
- `scripts/llm.py` — 不变
- `sources.json` — 格式不变（由后端 API 写入）
- `llm.config.json` — 格式不变（由后端 API 写入）
- `data.js` — 不变
