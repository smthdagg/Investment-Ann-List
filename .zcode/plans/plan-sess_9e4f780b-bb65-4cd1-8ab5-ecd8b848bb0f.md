# 合并 Vibe-Research 与 investment-news 实施计划

## 目标
在 `/Users/henry/investment-news` 原地改造：引入 Vibe-Research 的 React 前端 + FastAPI 后端全栈，**新闻部分换成 Vibe 的 newsradar（抓取+缓存+实时AI要点）**，**公告部分保留现有 investment-news 模式（fetch_announcements + digest_announcements + event_rules）**，后台管理在现有基础上**移植 Vibe 全部 AI 接入设置**。最终**单一前端 + 单一后端**。

## 最终目录结构
```
/Users/henry/investment-news/
├── frontend/              # [新] Vibe-Research React 前端（全 9 页面）
│   ├── src/
│   │   ├── pages/         # 含新增 Announcements.tsx 公告页
│   │   ├── lib/{api.ts, llm.ts, ai-models.ts, ...}  # api.ts 新增公告端点
│   │   └── components/layout/Layout.tsx  # NAV 增加"重要公告"入口
│   ├── package.json, vite.config.ts, tailwind.config.ts, ...
│   └── dist/              # build 产物（FastAPI 托管）
├── backend/               # [新] FastAPI 后端
│   ├── app.py             # 主入口：Vibe 端点 + 公告端点 + 静态托管 dist
│   ├── newsradar.py       # Vibe 资讯雷达（抓取+缓存）
│   ├── chat.py            # Vibe AI 对话（NDJSON 流式 + function-calling）
│   ├── cli_runtime.py     # Vibe 订阅 CLI 接入
│   ├── astock.py, gstock.py, market.py, portfolio.py, myreports.py  # Vibe 个股/持仓/研报
│   ├── fetch_announcements.py   # [迁移自 scripts/] 公告抓取（cninfo+HKEX）
│   ├── digest_announcements.py  # [迁移自 scripts/] 公告事件评分引擎
│   ├── news_sources.json        # [合并] 108源版本（Vibe）+ investment-news 独有5源 = 113源
│   ├── event_rules.json         # [迁移自根目录] 公告事件规则
│   ├── requirements.txt         # fastapi+uvicorn+requests+akshare+mootdx+pandas
│   └── .env.example
├── docs/                  # 保留（图标、截图）
├── manifest.json          # 保留（PWA）更新 start_url
├── Investment-Ann-List.app/  # 保留，更新启动脚本指向 uvicorn
├── scripts/macos-launcher.sh # 保留，更新为启动 uvicorn
├── STATUS.md, AGENTS.md   # 更新交接笔记
└── README.md              # 更新使用说明
```

旧文件处理：`server.py`、`scripts/fetch.py`、`scripts/digest.py`、`scripts/llm.py`、`index.html`、`sources.json`、`llm.config.json`、`data.js`、`data_announcements.js` 在迁移完成后**删除**（公告脚本已移入 backend/）。

## 实施步骤（7 步）

### 步骤 1：搭建骨架（拷贝 Vibe-Research）
- `cp -R /tmp/Vibe-Research/frontend /Users/henry/investment-news/frontend`
- `cp -R /tmp/Vibe-Research/backend /Users/henry/investment-news/backend`（排除 tests/、.gitignore 临时调整）
- 拷贝 `a-stock-data/`、`global-stock-data/`（Vibe 自带数据层文档，保留）
- 删除 `backend/.cache/`、`backend/tests/`（测试暂不迁移，降低复杂度）
- 合并 `news_sources.json`：以 Vibe 的 108 源为基础，补入 investment-news 独有的 5 源（MIT Tech Review/Universe Today/Science Daily Bio/Schneier on Security/SecurityWeek 去重）

### 步骤 2：迁移公告系统到 backend/
- `cp scripts/fetch_announcements.py backend/`
- `cp scripts/digest_announcements.py backend/`
- `cp event_rules.json backend/`
- 修正两个脚本的路径常量：`HERE = os.path.dirname(os.path.abspath(__file__))`（已是这样），`ROOT = HERE`（原来是 `os.path.dirname(HERE)`，因为现在脚本直接在 backend/ 而非 scripts/ 子目录）。**关键修改**：把 `ROOT` 改为 `HERE`，输出文件 `data_announcements.js` 写到 `backend/data_announcements.js`
- 保留 `.last_refresh_ann` 时间戳写到 `backend/`

### 步骤 3：扩展 backend/app.py — 新增公告端点 + 静态托管
在 `app.py` 末尾新增：
- **公告数据端点**：
  - `GET /api/announcements-data` → 读 `data_announcements.js`，解析 `window.ANNOUNCEMENTS`，返回 JSON
  - `POST /api/announcements/refresh` → 跑 `fetch_announcements.py` + `digest_announcements.py`（subprocess，带并发锁 `_refresh_state["ann"]`，409 拒绝重复，参考现有 server.py 逻辑）
  - `GET /api/event-rules` → 读 `event_rules.json`（回退到 digest_announcements 硬编码）
  - `POST /api/event-rules` → 保存 `event_rules.json`
  - `GET /api/last-refresh` → 返回 `{news, announcements}` 时间戳（news 用 radar 缓存 mtime，ann 用 .last_refresh_ann）
- **并发锁**：移植现有 `_refresh_state` dict + 409 机制，覆盖公告刷新
- **静态托管**：`app.mount("/", StaticFiles(directory="../frontend/dist", html=True), name="static")` 挂载 React 构建产物，让单 uvicorn 进程同时服务 API 和前端
- **CORS**：保留 Vibe 的 `VR_ALLOW_ORIGINS` 机制

### 步骤 4：前端新增公告页面
- 新建 `frontend/src/pages/Announcements.tsx`：
  - 复用 Vibe 的 GlassCard/PageHeader/Disclaimer 组件，保持玻璃主题风格
  - `useEffect` 调 `api.announcementsData()` 加载，按交易所分组（sh/sz/hk）渲染卡片
  - 热点公告区（score≥7）+ 全部公告区，按 score 降序、date 降序
  - 每条：情绪图标(🟢🔴🟡) + [代码]公司 · summary_zh · N分 + PDF/原文链接
  - 刷新按钮调 `api.announcementsRefresh()`，带 spin 动画和进度提示（复用 Vibe 的 Loader2 + RefreshCw 图标）
  - 路由：`/announcements`（总看板）、`/announcements/:exchange`（单所详情）
- 修改 `frontend/src/lib/api.ts` 新增：
  - `announcementsData()` → GET /api/announcements-data
  - `announcementsRefresh()` → POST /api/announcements/refresh
  - `eventRules()` → GET /api/event-rules
  - `saveEventRules(rules)` → POST /api/event-rules
  - `lastRefresh()` → GET /api/last-refresh
- 修改 `frontend/src/router.tsx` 新增 `/announcements` 和 `/announcements/:exchange` 路由
- 修改 `frontend/src/components/layout/Layout.tsx` 的 `NAV` 数组：在"资讯雷达"后插入 `{ to: "/announcements", icon: FileText, label: "重要公告" }`
- 修改 `frontend/src/pages/Intel.tsx`：`investment-news` tab 的 AI 今日要点改为**实时调用**（已经是 chatStream 模式，保持），但数据源从 `/api/radar` 取（Vibe newsradar）——确认无需大改，原生支持

### 步骤 5：后台管理 — 移植 Vibe 全部 AI 接入设置
Vibe 的 `Settings.tsx`（"接入 AI"页）**已包含全部 AI 接入设置**：订阅接入(cli-claude/qwen/deepseek/codex) + API接入(11个模型预设+自定义) + 后端访问密钥。这部分**无需额外开发**，原样保留即可。
- 额外在 Settings 页底部新增"📋 公告事件规则"折叠区，移植现有 `renderRulesTab` 的功能为 React 版本：
  - 加载 `api.eventRules()`，渲染沪深/港股两组规则编辑表（分数/信号/分类/正则/降级）
  - 保存调 `api.saveEventRules(rules)`
  - 复用 Vibe 的 toast 提示
- 这样"后台管理"= Settings 页（AI 接入） + 公告规则编辑，全部设置集中一处

### 步骤 6：更新启动器与配置
- `Investment-Ann-List.app/Contents/MacOS/Investment-Ann-List`（shell 脚本）：改为先 `cd backend && python3 -m uvicorn app:app --host 127.0.0.1 --port 8900`，再 `open http://localhost:8900/`。保留 `INVESTMENT_ANN_LIST_ROOT` 环境变量逻辑
- `scripts/macos-launcher.sh`：同步更新为启动 uvicorn，端口探测改为 8900
- `manifest.json`：`start_url` 改为 `/`，`theme_color` 保留橙红
- 新建 `backend/requirements.txt`：完整依赖（fastapi+uvicorn+requests+akshare+mootdx+pandas）
- 新建根目录 `README.md`：说明 `cd frontend && npm install && npm run build` + `cd backend && pip install -r requirements.txt && uvicorn app:app --port 8900`

### 步骤 7：清理旧文件 + 测试
- 删除旧文件：`server.py`、`scripts/{fetch,digest,llm}.py`、`scripts/build_sources.py`、`index.html`、`sources.json`、`llm.config.json`、`data.js`、`data_announcements.js`（运行时再生）
- 保留：`scripts/macos-launcher.sh`、`Investment-Ann-List.app/`、`docs/`、`manifest.json`
- **测试清单**：
  1. `cd frontend && npm install && npm run build` 构建成功
  2. `cd backend && pip install -r requirements.txt`
  3. `uvicorn app:app --port 8900` 启动，访问 `http://localhost:8900/` 看到 React 页面
  4. `/api/health` 返回 ok
  5. `/api/radar` 返回赛道骨架或缓存数据
  6. `/api/radar/refresh` 触发抓取（20-40s）后 `/api/radar` 有数据
  7. `/api/announcements-data` 返回公告（首次需先 refresh）
  8. `/api/announcements/refresh` 跑通 fetch+digest，热点公告有 score
  9. `/api/event-rules` GET/POST 正常
  10. `/api/last-refresh` 返回两个时间戳
  11. 并发刷新 `/api/announcements/refresh` 第二次返回 409
  12. 前端"资讯雷达"页能看 12 赛道 + AI 要点（配置 AI 后）
  13. 前端"重要公告"页能看沪深港热点公告
  14. 前端"接入 AI"页能保存配置（localStorage）
  15. 前端公告规则编辑能保存

## 关键技术决策
1. **新闻 AI 要点改为实时调用**：Vibe 模式是前端 `chatStream` 把赛道资讯打包发给用户配置的 AI，不再预生成写盘。符合用户"换 newsradar 抓取+缓存，保留 AI 今日要点"的选择。
2. **公告保留预生成模式**：`fetch_announcements.py` + `digest_announcements.py` 仍是 subprocess 串行跑，结果写 `data_announcements.js`，前端读这个文件。保持现有评分引擎不变。
3. **公告数据通过 API 提供**：前端不再用 `<script src="data_announcements.js">`，改为 `GET /api/announcements-data`，由 FastAPI 读文件解析返回 JSON。这样前端是纯 React，不依赖全局 window 变量。
4. **单后端单前端**：FastAPI 同时服务 `/api/*` 和静态前端（`frontend/dist`），一个 uvicorn 进程搞定。
5. **并发锁移植**：公告刷新的 409 机制从现有 server.py 移植到 app.py。

## 风险与回滚
- 风险：akshare/mootdx 安装可能慢或有网络问题 → 应对：这些只影响个股页，新闻+公告+AI 不依赖它们，装不上也能跑（端点 501 降级）
- 风险：React 构建链（Node 18+）用户环境可能没有 → 应对：先检查 node 版本，提示安装
- 回滚：所有旧文件在 git 历史，`git checkout` 可恢复。迁移前先 `git commit` 当前状态

## 不做的事
- 不迁移 Vibe 的 tests/（降低复杂度，后续可补）
- 不做数据库持久化（Vibe 全用本地文件/localStorage，保持）
- 不改 Vibe 的 UI 主题（保持暖橙玻璃风格，符合"维持现有风格"——这里"现有"指合并后主体是 Vibe 风格）
- 不合并 sources.json 的红线关键词（两边完全一致，直接用 Vibe 版）