# 开发进度

> 最后更新: 2026-07-17 22:00 by ZCode

## 当前任务: 合并 Vibe-Research 与 investment-news

| 步骤 | 状态 | Agent | 备注 |
|------|------|-------|------|
| 1. 搭建骨架(拷贝 Vibe frontend/backend + 合并 sources) | ✅完成 | ZCode | 112 源 |
| 2. 迁移公告系统到 backend/ | ✅完成 | ZCode | 路径修正 ROOT=HERE |
| 3. 扩展 app.py(公告端点+并发锁+静态托管) | ✅完成 | ZCode | SPA fallback 已修 |
| 4. 前端公告页面 Announcements.tsx | ✅完成 | ZCode | 路由+NAV+api.ts |
| 5. Settings 页公告规则编辑区 | ✅完成 | ZCode | React 版 renderRulesTab |
| 6. 更新启动器/manifest/requirements/README | ✅完成 | ZCode | uvicorn :8900 |
| 7. 清理旧文件 + 完整测试 | ✅完成 | ZCode | 15 项全通过 |

状态图例: ✅完成 🔄进行中 ⬜待开始 ❌阻塞

## 交接笔记

### ZCode -> 下一个Agent (2026-07-17 22:00)
- **做了什么**: 完成 Vibe-Research 与 investment-news 的合并。引入 React+FastAPI 全栈，新闻部分用 Vibe 的 newsradar（抓取+缓存+实时AI要点），公告部分保留现有 fetch+digest+event_rules 模式，后台 Settings 页移植了 Vibe 全部 AI 接入设置 + 公告规则编辑。单一前端(frontend/dist) + 单一后端(uvicorn :8900)。
- **改了哪些文件**:
  - 新增 `frontend/`（Vibe React 前端 + 新增 Announcements.tsx 公告页）
  - 新增 `backend/`（Vibe FastAPI 后端 + 迁入 fetch_announcements.py/digest_announcements.py/event_rules.json，app.py 扩展公告端点+并发锁+SPA托管）
  - 修改 `Investment-Ann-List.app/Contents/MacOS/Investment-Ann-List`（改启动 uvicorn）
  - 修改 `scripts/macos-launcher.sh`（改启动 uvicorn :8900）
  - 修改 `manifest.json`（start_url 改 /）
  - 修改 `.gitignore`（加 node_modules/dist/.cache）
  - 重写 `README.md`
  - 删除旧文件: server.py/index.html/sources.json/llm.config.json/data.js/scripts/{fetch,digest,llm}.py 等
- **下一步**: 
  - 如需个股数据页功能，装 `pip install akshare mootdx pandas`（否则那些端点返回 501，不影响新闻+公告+AI）
  - 可考虑把 `data_announcements.js` 的 `window.ANNOUNCEMENTS` 全局变量命名改为更语义化的（当前前端已改用 API 读取，不再依赖此变量，但后端文件格式保留）
- **注意事项**:
  - 启动前必须先 `cd frontend && npm run build`（否则 .app 启动器会提示前端未构建）
  - uvicorn 必须用 `--app-dir backend` 启动，否则同级模块导入失败
  - Python 3.9 可用（Vibe 要求 3.10+ 但实测 3.9 兼容，因 `from __future__ import annotations`）
  - 公告刷新约 2-3 分钟，有并发锁（409），前端有进度提示

## 决策日志

<!--
  记录重要技术决策，格式：
  - YYYY-MM-DD: [决策内容] ([Agent名])
-->

## 已知问题 / 技术债

<!--
  记录发现的问题和待还的技术债
-->
