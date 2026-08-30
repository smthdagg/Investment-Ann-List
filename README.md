# Investment-Ann-List · 投研资讯与公告看板

Investment-Ann-List 全栈（React + FastAPI）+ investment-news 公告系统的合并版。

- **资讯雷达**：12 赛道 112 个公开 RSS 源，AI 实时提炼今日要点
- **重要公告**：沪深港交易所公告，正则事件评分引擎自动识别热点（迁移自 investment-news）
- **AI 接入**：订阅接入（本机 CLI 免 key）+ API 接入（多模型预设），全部在「接入 AI」页配置
- 个股数据 / 每日复盘 / 自选股 / 持仓 / 研报 / 研究记录（来自 Investment-Ann-List）

## 目录结构

```
investment-news/
├── frontend/          # React 前端（vite 构建）
├── backend/           # FastAPI 后端（uvicorn :8900）
│   ├── app.py         # 主入口：API 端点 + 静态托管前端
│   ├── newsradar.py   # 资讯雷达抓取+缓存
│   ├── chat.py        # AI 对话（NDJSON 流式）
│   ├── fetch_announcements.py   # 公告抓取（cninfo+HKEX）
│   ├── digest_announcements.py  # 公告事件评分
│   └── event_rules.json         # 公告事件规则（可在前端编辑）
├── Investment-Ann-List.app/  # macOS 双击启动器
└── scripts/macos-launcher.sh # 命令行启动器
```

## 快速开始

### 1. 构建前端（首次或改前端后）

```bash
cd frontend
npm install
npm run build    # 产物到 frontend/dist/
```

### 2. 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

> 个股数据页（复盘/个股/板块等）需要 `akshare`/`mootdx`/`pandas`，装不上时那些端点返回 501，不影响资讯雷达和公告。

### 3. 启动

```bash
cd backend
uvicorn app:app --host 127.0.0.1 --port 8900
```

打开 http://localhost:8900/ 即可。

或用启动器（会自动构建检测 + 后台启动）：

```bash
scripts/macos-launcher.sh /Users/henry/investment-news
```

macOS 双击 `Investment-Ann-List.app` 也可。

## 开发模式

前后端分跑，vite 代理 `/api` 到 8900：

```bash
# 终端1：后端
cd backend && uvicorn app:app --port 8900 --reload

# 终端2：前端（热更新）
cd frontend && npm run dev    # http://localhost:5899
```

## 主要端点

| 端点 | 功能 |
|---|---|
| `GET /api/health` | 健康检查 |
| `GET /api/radar` | 资讯雷达（读缓存） |
| `POST /api/radar/refresh` | 强制重抓 RSS |
| `GET /api/announcements-data` | 公告数据（沪深港） |
| `POST /api/announcements/refresh` | 刷新公告（带并发锁） |
| `GET/POST /api/event-rules` | 公告事件规则 |
| `POST /api/chat` | AI 对话（NDJSON 流式） |
| `GET /api/last-refresh` | 新闻/公告刷新时间 |

---

## OpenWrt 私有源安装 / Install from the private OpenWrt feed

本项目已在私有 OpenWrt 软件源中预留目录（目录名与仓库同名）：
`https://smthdagg.github.io/Smthdagg-Repo-feeds/Investment-Ann-List/`

包发布后，在 OpenWrt 路由器上执行 / Once packages are published, run on the router:

```sh
# 1) 导入签名公钥（一次即可，长期不变） / import the signing key (once, long-lived)
wget -O /etc/opkg/keys/f7050198aa77cf15 \
  https://raw.githubusercontent.com/smthdagg/Smthdagg-Repo-feeds/main/wloc.pub
# 2) 添加本项目源 / add this project's feed
echo "src/gz Investment-Ann-List https://smthdagg.github.io/Smthdagg-Repo-feeds/Investment-Ann-List" \
  >> /etc/opkg/customfeeds.conf
# 3) 安装 / install
opkg update && opkg install Investment-Ann-List
```

> 状态：目录已预留，尚未发布 OpenWrt 包；发布后本节会更新为具体版本号。
>
> Status: directory reserved, no packages published yet; this section will be updated with concrete versions once packages ship.
