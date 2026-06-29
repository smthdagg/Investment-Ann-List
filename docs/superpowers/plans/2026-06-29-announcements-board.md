# 公告看板 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新增上市公司公告看板模块，覆盖上海/深圳交易所公告，NLP 自动评分排序

**Architecture:** 新增 `fetch_announcements.py`（cninfo 抓取）→ `digest_announcements.py`（LLM 分析）→ `data_announcements.js`（数据存储）→ `index.html`（前端渲染），后端新增两个 API

**Tech Stack:** Python 标准库（urllib）+ 已有 llm.py + JavaScript

---

## File Structure

| 文件 | 类型 | 职责 |
|------|------|------|
| `scripts/fetch_announcements.py` | Create | 从 cninfo 抓取沪深公告，写入 `data_announcements.js` |
| `scripts/digest_announcements.py` | Create | NLP 分析（情感/评分/分类/摘要），score<5 丢弃，写回 |
| `data_announcements.js` | Create | 公告数据文件（初始空结构） |
| `server.py` | Modify | 新增 `/api/refresh-announcements` 和 `/api/last-refresh` |
| `index.html` | Modify | 侧边栏、路由、公告视图、双刷新按钮 |

---

### Task 1: 创建公告数据文件（`data_announcements.js`）

**Files:**
- Create: `data_announcements.js`

- [ ] **Step 1: 创建空数据文件**

```javascript
window.ANNOUNCEMENTS = {
  "fetch_time": null,
  "stats": {"total": 0, "hot": 0, "sh": 0, "sz": 0, "hk": 0},
  "industries": [
    {"key":"sh","name":"上海交易所","accent":"#e74c3c","total":0,"items":[]},
    {"key":"sz","name":"深圳交易所","accent":"#3498db","total":0,"items":[]},
    {"key":"hk","name":"香港交易所","accent":"#f39c12","total":0,"items":[]}
  ]
};
```

- [ ] **Step 2: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add data_announcements.js
git commit -m "chore: add empty announcements data file"
```

---

### Task 2: 创建 `scripts/fetch_announcements.py`

**Files:**
- Create: `scripts/fetch_announcements.py`

**逻辑：** POST 请求 cninfo API，解析 JSON，提取公告数据，写入 `data_announcements.js`

- [ ] **Step 1: 实现抓取脚本**

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_announcements.py —— 沪深公告抓取(cninfo)。零第三方依赖。"""
import json, os, sys, urllib.request, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_FILE = os.path.join(ROOT, "data_announcements.js")

CNINFO_URL = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Referer": "http://www.cninfo.com.cn/new/commonUrl/pageOfSearch"
}

def fetch_plate(plate, page_size=30):
    """按交易所板块抓取公告"""
    data = urllib.parse.urlencode({
        "pageNum": 1,
        "pageSize": page_size,
        "plate": plate,
        "column": "szse",
        "tabName": "fulltext",
        "stock": "",
        "searchkey": "",
        "category": "",
        "trade": "",
        "seDate": "",
        "sortName": "",
        "sortType": "",
        "isHLtitle": "true"
    }).encode("utf-8")
    req = urllib.request.Request(CNINFO_URL, data=data, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    items = []
    for ann in result.get("announcements", []):
        items.append({
            "code": ann.get("secCode", ""),
            "company": ann.get("secName", ""),
            "title": ann.get("announcementTitle", "").replace("<em>","").replace("</em>",""),
            "date": ann.get("announcementDate", ""),
            "pdf_url": "http://static.cninfo.com.cn/" + ann.get("adjunctUrl", "") if ann.get("adjunctUrl") else "",
            "exchange": plate
        })
    return items

def main():
    # 读已有数据
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            txt = f.read()
        data = json.loads(txt[txt.index("{"):txt.rindex("}")+1])
    else:
        data = {"fetch_time": None, "stats": {"total":0,"hot":0,"sh":0,"sz":0,"hk":0},
                "industries":[
                    {"key":"sh","name":"上海交易所","accent":"#e74c3c","total":0,"items":[]},
                    {"key":"sz","name":"深圳交易所","accent":"#3498db","total":0,"items":[]},
                    {"key":"hk","name":"香港交易所","accent":"#f39c12","total":0,"items":[]}
                ]}

    # 抓取沪深
    sh_items = fetch_plate("sh")
    sz_items = fetch_plate("sz")

    # 更新数据
    sh_ind = next(ind for ind in data["industries"] if ind["key"] == "sh")
    sz_ind = next(ind for ind in data["industries"] if ind["key"] == "sz")
    sh_ind["items"] = sh_items
    sz_ind["items"] = sz_items
    sh_ind["total"] = len(sh_items)
    sz_ind["total"] = len(sz_items)

    # 保留原有港股（空列表先占位）
    hk_ind = next(ind for ind in data["industries"] if ind["key"] == "hk")
    hk_ind["total"] = len(hk_ind["items"])

    # 更新统计
    data["fetch_time"] = None  # 等待 digest 后设置
    data["stats"]["sh"] = sh_ind["total"]
    data["stats"]["sz"] = sz_ind["total"]
    data["stats"]["hk"] = hk_ind["total"]
    data["stats"]["total"] = sh_ind["total"] + sz_ind["total"] + hk_ind["total"]
    data["stats"]["hot"] = 0  # 重置，digest 重新计算

    # 写文件
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        f.write("window.ANNOUNCEMENTS = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")

    print("fetch_announcements: SH=%d SZ=%d total=%d" % (len(sh_items), len(sz_items), data["stats"]["total"]))

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 测试抓取**

```bash
cd /Users/henry/Documents/Investment/investment-news
python3 scripts/fetch_announcements.py
# 期望输出: fetch_announcements: SH=30 SZ=30 total=60
ls -la data_announcements.js
# 验证文件内容
python3 -c "import json; f=open('data_announcements.js'); txt=f.read(); d=json.loads(txt[txt.index('{'):txt.rindex('}')+1]); print('SH items:', len(d['industries'][0]['items']), 'SZ items:', len(d['industries'][1]['items']))"
```

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add scripts/fetch_announcements.py data_announcements.js
git commit -m "feat: add cninfo announcement fetching script"
```

---

### Task 3: 创建 `scripts/digest_announcements.py`

**Files:**
- Create: `scripts/digest_announcements.py`

**逻辑：** 读 `data_announcements.js` → 每批公告调 LLM 做 NLP 分析（情感/评分/分类/摘要）→ score<5 丢弃 → 标记 hot → 写回

- [ ] **Step 1: 实现 NLP 分析脚本**

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_announcements.py —— 公告 NLP 分析(情感/评分/分类/摘要)。复用 llm.py。"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_FILE = os.path.join(ROOT, "data_announcements.js")
WORKERS = 3

SYS = ("你是一个A股上市公告分析专家。给你一批公告请逐条分析，返回JSON。\n"
       "分析内容:\n"
       "1) summary_zh: 一句话中文摘要(≤30字)\n"
       "2) category: 按此分类 [重大合同, 资产重组, 人事变动, 处罚监管, 业绩报告, 融资股权, 增减持, 诉讼仲裁, 公司治理, 分红送转]\n"
       "3) sentiment: 情感倾向 [积极, 消极, 中性]\n"
       "4) score: 重要性评分 1-10\n"
       "输出格式:\n"
       '{"items":[{"i":0,"summary_zh":"...","category":"...","sentiment":"...","score":...}]}')

def process_items(items, exchange_name):
    """分析一批公告"""
    if not items:
        return items
    # 已有分析结果则跳过（只处理新抓取的无分析数据）
    if all(it.get("score") for it in items):
        return items
    lines = ["交易所:" + exchange_name, "公告:"]
    for i, it in enumerate(items):
        lines.append("%d. [%s] %s | %s" % (i, it.get("code",""), it.get("title",""), it.get("date","")))
    user = "\n".join(lines)
    try:
        resp = llm.call(SYS, user, llm.load_config(ROOT))
        d = _extract_json(resp)
        if not d:
            resp = llm.call(SYS, user, llm.load_config(ROOT))
            d = _extract_json(resp)
        if d and "items" in d:
            scores = {}
            for x in d["items"]:
                if isinstance(x, dict) and "i" in x:
                    scores[x["i"]] = x
            result = []
            for i, it in enumerate(items):
                info = scores.get(i, {})
                score = info.get("score", 0)
                if not isinstance(score, (int, float)):
                    score = 0
                if score < 5:
                    continue  # 丢弃低分
                it["summary_zh"] = info.get("summary_zh", "")
                it["category"] = info.get("category", "公司治理")
                it["sentiment"] = info.get("sentiment", "中性")
                it["score"] = int(score)
                it["hot"] = score >= 7
                result.append(it)
            return result
    except Exception as e:
        print("  digest error: %s" % e, file=sys.stderr)
    return items

def _extract_json(text):
    """非严格 JSON 提取"""
    text = text.strip()
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    s = text.find("{")
    e = text.rfind("}")
    if s >= 0 and e > s:
        text = text[s:e+1]
    try:
        return json.loads(text)
    except:
        return None

def main():
    cfg = llm.load_config(ROOT)
    # 读数据
    if not os.path.exists(DATA_FILE):
        print("data_announcements.js not found", file=sys.stderr)
        return
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        txt = f.read()
    data = json.loads(txt[txt.index("{"):txt.rindex("}")+1])

    total_processed = 0
    total_hot = 0
    # 只处理沪深（港股后续）
    for ind in data["industries"]:
        if ind["key"] == "hk":
            continue
        if not ind["items"]:
            continue
        print("  digest %s (%d items)..." % (ind["name"], len(ind["items"])))
        ind["items"] = process_items(ind["items"], ind["name"])
        ind["total"] = len(ind["items"])
        hot = sum(1 for it in ind["items"] if it.get("hot"))
        total_hot += hot
        total_processed += ind["total"]
        print("    -> %d items, %d hot" % (ind["total"], hot))

    data["stats"]["sh"] = data["industries"][0]["total"]
    data["stats"]["sz"] = data["industries"][1]["total"]
    data["stats"]["hot"] = total_hot
    data["stats"]["total"] = data["industries"][0]["total"] + data["industries"][1]["total"] + data["industries"][2]["total"]
    data["fetch_time"] = time.strftime("%Y-%m-%dT%H:%M:%S")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        f.write("window.ANNOUNCEMENTS = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    print("digest_announcements done: %d items, %d hot" % (total_processed, total_hot))

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 测试抓取 + NLP 全流程**

```bash
cd /Users/henry/Documents/Investment/investment-news
python3 scripts/fetch_announcements.py
python3 scripts/digest_announcements.py
# 验证结果
python3 -c "
import json
f=open('data_announcements.js'); txt=f.read(); d=json.loads(txt[txt.index('{'):txt.rindex('}')+1])
for ind in d['industries'][:2]:
    print('%s: %d items, %d hot' % (ind['name'], ind['total'], sum(1 for it in ind['items'] if it.get('hot'))))
    for it in ind['items'][:2]:
        print('  [%d] %s | %s | %s | %s' % (it.get('score',0), it.get('company',''), it.get('summary_zh',''), it.get('sentiment',''), it.get('category','')))
print('hot total: %d' % d['stats']['hot'])
"
```

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add scripts/digest_announcements.py data_announcements.js
git commit -m "feat: add NLP analysis for announcements (sentiment/score/category)"
```

---

### Task 4: 更新 `server.py` — 新增 API 端点

**Files:**
- Modify: `server.py`

**新增：** `/api/refresh-announcements` 触发 fetch + digest 公告流程，`/api/last-refresh` 返回最后刷新时间

- [ ] **Step 1: 添加两个新 API**

在 `do_GET` 中的 `check-claude` 之后添加：

```python
    if self.path == "/api/refresh-announcements":
        return self._refresh_announcements()
    if self.path == "/api/last-refresh":
        return self._last_refresh()
```

在 `do_POST` 中的 `llm-config` 之后添加：

```python
    if self.path.startswith("/api/refresh-announcements"):
        return self._refresh_announcements()
```

添加 `_refresh_announcements` 和 `_last_refresh` 方法（放在 `_check_claude` 之后）：

```python
    def _refresh_announcements(self):
        try:
            py = sys.executable
            env = child_env()
            r1 = subprocess.run([py, "scripts/fetch_announcements.py"], cwd=HERE, env=env,
                                capture_output=True, text=True, timeout=600)
            r2 = subprocess.run([py, "scripts/digest_announcements.py"], cwd=HERE, env=env,
                                capture_output=True, text=True, timeout=1200)
            ok = (r2.returncode == 0 and r1.returncode == 0)
            payload = {"ok": ok, "fetch": (r1.stdout or "")[-500:], "digest": (r2.stdout or "")[-500:]}
            if not ok:
                payload["error"] = ((r2.stderr or "") + (r1.stderr or ""))[-500:]
            code = 200 if ok else 500
        except Exception as e:
            payload, code = {"ok": False, "error": str(e)}, 500
        import time
        # 写时间戳到临时文件
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(os.path.join(HERE, ".last_refresh_ann"), "w") as f:
                f.write(ts)
        except:
            pass
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _last_refresh(self):
        news_ts = ""
        ann_ts = ""
        try:
            with open(os.path.join(HERE, ".last_refresh"), "r") as f:
                news_ts = f.read().strip()
        except:
            pass
        try:
            with open(os.path.join(HERE, ".last_refresh_ann"), "r") as f:
                ann_ts = f.read().strip()
        except:
            pass
        # 也尝试从 data_announcements.js 读取
        if not ann_ts:
            try:
                with open(os.path.join(HERE, "data_announcements.js"), "r", encoding="utf-8") as f:
                    txt = f.read()
                import json as _json
                d = _json.loads(txt[txt.index("{"):txt.rindex("}")+1])
                if d.get("fetch_time"):
                    ann_ts = d["fetch_time"]
            except:
                pass
        body = json.dumps({"news": news_ts, "announcements": ann_ts}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)
```

同时更新现有 `_refresh` 方法，让它也写 `.last_refresh` 时间戳文件。在 `_refresh` 方法的 `payload = {"ok": ok, ...}` 行之前加上：

```python
            import time
            if ok:
                with open(os.path.join(HERE, ".last_refresh"), "w") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M:%S"))
```

- [ ] **Step 2: 测试 API**

```bash
kill $(lsof -ti:8793) 2>/dev/null; sleep 1
cd /Users/henry/Documents/Investment/investment-news && python3 server.py &
sleep 2

echo "=== GET /api/last-refresh ==="
curl -s http://localhost:8793/api/last-refresh

echo ""
echo "=== POST /api/refresh-announcements ==="
curl -s -X POST http://localhost:8793/api/refresh-announcements | python3 -c "import sys,json; d=json.load(sys.stdin); print('ok:', d.get('ok'), 'fetch items:', len(d.get('fetch','')), 'digest:', len(d.get('digest','')))"

echo ""
echo "=== GET /api/last-refresh after refresh ==="
curl -s http://localhost:8793/api/last-refresh
```

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add server.py
git commit -m "feat: add /api/refresh-announcements and /api/last-refresh endpoints"
```

---

### Task 5: 更新 `index.html` — 侧边栏公告入口 + 路由

**Files:**
- Modify: `index.html`

- [ ] **Step 1: 加载 `data_announcements.js`**

在 `index.html` 的 `<script src="data.js"></script>` 之后添加：

```html
<script src="data_announcements.js"></script>
```

- [ ] **Step 2: 侧边栏新增公告项**

在侧边栏生成代码中找到 "后台管理" 之前的位置，插入公告条目：

```javascript
// 公告分隔
var annSep = document.createElement('div');
annSep.style.cssText = 'height:1px;background:hsl(var(--border));margin:6px 12px;';
nav.appendChild(annSep);

// 公告总看板
var annOvItem = document.createElement('div');
annOvItem.className = 'nav-item'; annOvItem.dataset.key = '__announcements';
annOvItem.innerHTML = '<span class="nm" style="font-weight:600">● 公告总看板</span><span class="cnt">●</span>';
annOvItem.onclick = function(){ window.location.hash = '#/announcements'; };
nav.appendChild(annOvItem);

// 三所（使用 ANNOUNCEMENTS 数据中的统计）
var annData = window.ANNOUNCEMENTS || {industries:[]};
annData.industries.forEach(function(ind){
  var item = document.createElement('div');
  item.className = 'nav-item'; item.dataset.key = '__ann_' + ind.key;
  item.innerHTML = '<span class="nm">' + esc(ind.name) + '</span><span class="cnt">' + (ind.total||0) + '</span>';
  item.onclick = function(){ window.location.hash = '#/announcements/' + ind.key; };
  nav.appendChild(item);
});
```

- [ ] **Step 3: 添加公告路由**

在 `route()` 函数中，在 `#/admin` 分支之前添加：

```javascript
    if(hash.startsWith('#/announcements/')){
      var key = hash.replace('#/announcements/','');
      renderAnnouncementExchange(key);
      return;
    }
    if(hash === '#/announcements'){
      renderAnnouncementsOverview();
      return;
    }
```

- [ ] **Step 4: 侧边栏高亮支持公告项**

在 `setActive` 函数的侧边栏高亮逻辑中添加公告 key 的判断：

```javascript
    var isAnn = key && key.startsWith('__ann_');
    var isAnnOv = key === '__announcements';
    var specialKeys = {'__overview':1,'__admin':1,'__announcements':1};
    ...if(on && (n.dataset.key in specialKeys || isAnn)){
      n.querySelector('.nm').style.color = 'hsl(var(--foreground))';
    }
```

- [ ] **Step 5: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add announcements sidebar entries and routes"
```

---

### Task 6: 实现公告视图渲染函数

**Files:**
- Modify: `index.html`

- [ ] **Step 1: 实现 `renderAnnouncementsOverview()`（公告总看板）**

在 `renderAdmin` 之前添加：

```javascript
// 公告总看板
function renderAnnouncementsOverview(){
  var A = window.ANNOUNCEMENTS || {industries:[], stats:{}};
  var stats = A.stats || {};
  document.getElementById('head').innerHTML =
    '<div class="ttl"><span class="bdg" style="background:hsl(var(--primary)/.14);color:hsl(var(--primary))">●</span>'
    + '<h1>公告总看板</h1></div>'
    + '<div class="sub">共 <b>'+(stats.total||0)+'</b> 条公告 · 热点 <b>'+(stats.hot||0)+'</b> 条'+
    (A.fetch_time?' · 更新 '+A.fetch_time:'')+'</div>';
  var board = document.getElementById('board');
  // 收集所有公告并按评分排序
  var all = [];
  (A.industries||[]).forEach(function(ind){
    (ind.items||[]).forEach(function(it){
      it._exchange = ind.key;
      it._exname = ind.name;
      it._accent = ind.accent;
      all.push(it);
    });
  });
  all.sort(function(a,b){ return (b.score||0) - (a.score||0) || b.date.localeCompare(a.date); });
  var hot = all.filter(function(it){ return it.hot; });
  var html = '<div class="list" style="max-width:1400px">';
  // 热门公告区
  if(hot.length){
    html += '<div class="digest" style="border-color:hsl(var(--primary)/.3);background:hsl(var(--primary)/.06);margin:0 0 16px 0">'
      + '<div class="dh">🔥 热门公告</div><ul>';
    hot.slice(0,10).forEach(function(it){
      var se = it.sentiment||'中性';
      var seIcon = se==='积极'?'🟢':(se==='消极'?'🔴':'🟡');
      html += '<li style="margin-bottom:6px"><span class="b" style="background:hsl(var(--primary))"></span>'
        + seIcon+' '+esc(it.sentiment)+'  <strong>'+esc(it.company||it.code)+'</strong> · '+esc(it.summary_zh||it.title)
        + ' <span style="color:hsl(var(--muted-foreground));font-size:12px">'+it.score+'分</span>'
        + (it.pdf_url?' <a href="'+it.pdf_url+'" target="_blank" style="text-decoration:none;font-size:13px;color:hsl(var(--muted-foreground))" title="查看PDF">📄</a>':'')
        + '</li>';
    });
    html += '</ul></div>';
  }
  // 全部公告
  all.forEach(function(it){
    var se = it.sentiment||'中性';
    var seIcon = se==='积极'?'🟢':(se==='消极'?'🔴':'🟡');
    var exColor = it._accent || 'hsl(var(--muted-foreground))';
    html += '<div class="row" style="display:flex;gap:14px;padding:12px 0;border-bottom:1px solid hsl(var(--border))">'
      + '<span class="rdot" style="width:4px;height:4px;border-radius:50%;background:'+exColor+';flex-shrink:0;margin-top:7px"></span>'
      + '<div class="rbody">'
      + '<div style="font-size:14px;font-weight:500">'
      + (it.hot?'🔥 ':'')+seIcon+' <span style="font-family:monospace;font-size:12px;color:'+exColor+'">['+it.code+']</span> '
      + esc(it.company||'')+' · '+esc(it.summary_zh||it.title)
      + ' <span style="color:hsl(var(--muted-foreground));font-size:12px">'+it.score+'分</span>'
      + (it.pdf_url?' <a href="'+it.pdf_url+'" target="_blank" style="text-decoration:none;font-size:14px;color:hsl(var(--muted-foreground))" title="查看PDF">📄</a>':'')
      + '</div>'
      + '<div style="margin-top:2px;font-size:12px;color:hsl(var(--muted-foreground))">'
      + it.date+' · '+it._exname+' · '+(it.category||'')+' · '+se
      + '</div></div></div>';
  });
  html += '</div>';
  board.className = '';
  board.innerHTML = html;
  // 高亮侧边栏
  document.querySelectorAll('.nav-item').forEach(function(n){
    var on = n.dataset.key==='__announcements'; n.classList.toggle('active', on);
    n.style.background = on ? 'hsl(var(--muted))' : '';
    if(on) n.querySelector('.nm').style.color = 'hsl(var(--foreground))';
  });
}
```

- [ ] **Step 2: 实现 `renderAnnouncementExchange(key)`（交易所公告列表）**

```javascript
// 交易所公告列表
function renderAnnouncementExchange(key){
  var A = window.ANNOUNCEMENTS || {industries:[]};
  var ind = (A.industries||[]).find(function(x){ return x.key === key; });
  if(!ind){ renderAnnouncementsOverview(); return; }
  var ac = ind.accent || 'hsl(var(--muted-foreground))';
  document.getElementById('head').innerHTML =
    '<div class="ttl"><span class="bdg" style="background:'+hexA(ac,.14)+';color:'+ac+'">●</span>'
    + '<h1>'+esc(ind.name)+'</h1></div>'
    + '<div class="sub">共 <b>'+(ind.total||0)+'</b> 条公告 · 热点 <b>'+(ind.items.filter(function(x){return x.hot;}).length)+'</b> 条</div>';
  var board = document.getElementById('board');
  var items = (ind.items||[]).slice().sort(function(a,b){
    return (b.score||0) - (a.score||0) || b.date.localeCompare(a.date);
  });
  var html = '<div class="list" style="max-width:1400px">';
  items.forEach(function(it){
    var se = it.sentiment||'中性';
    var seIcon = se==='积极'?'🟢':(se==='消极'?'🔴':'🟡');
    html += '<div class="row" style="display:flex;gap:14px;padding:12px 0;border-bottom:1px solid hsl(var(--border))">'
      + '<span class="rdot" style="width:4px;height:4px;border-radius:50%;background:'+ac+';flex-shrink:0;margin-top:7px"></span>'
      + '<div class="rbody">'
      + '<div style="font-size:14px;font-weight:500">'
      + (it.hot?'🔥 ':'')+seIcon+' <span style="font-family:monospace;font-size:12px;color:'+ac+'">['+it.code+']</span> '
      + esc(it.company||'')+' · '+esc(it.summary_zh||it.title)
      + ' <span style="margin-left:8px;font-size:12px;color:hsl(var(--muted-foreground));font-weight:400">'+it.score+'分</span>'
      + (it.pdf_url?' <a href="'+it.pdf_url+'" target="_blank" style="text-decoration:none;font-size:14px;color:hsl(var(--muted-foreground))" title="查看PDF">📄</a>':'')
      + '</div>'
      + '<div style="margin-top:2px;font-size:12px;color:hsl(var(--muted-foreground))">'
      + it.date+' · '+(it.category||'')+' · '+se+' · '+(it.summary_zh?esc(it.title):'')
      + '</div></div></div>';
  });
  html += '</div>';
  board.className = '';
  board.innerHTML = html;
  // 高亮侧边栏
  document.querySelectorAll('.nav-item').forEach(function(n){
    var on = n.dataset.key==='__ann_'+key; n.classList.toggle('active', on);
    n.style.background = on ? 'hsl(var(--muted))' : '';
    if(on) n.querySelector('.nm').style.color = 'hsl(var(--foreground))';
  });
}
```

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add announcements overview and exchange list views"
```

---

### Task 7: 双刷新按钮 + 时间戳

**Files:**
- Modify: `index.html`

- [ ] **Step 1: 将原有单个 ⟳ 按钮改为两个按钮，显示时间戳**

在 brand 区域中，找到原有的刷新按钮代码：

原代码大约在 `boot()` 的 `var brand = ...` 或 `var op = document.createElement(...)` 附近。

替换为：

```javascript
// 按钮区域
var btnArea = document.createElement('div');
btnArea.style.cssText = 'display:flex;gap:4px;margin-top:4px;';

// 新闻刷新按钮
var newsBtn = document.createElement('button');
newsBtn.title = '刷新新闻';
newsBtn.style.cssText = '...原有刷新按钮样式...';
newsBtn.innerHTML = '⟳ 新闻 <span id="newsTime" style="font-size:10px;font-weight:400"></span>';
newsBtn.onclick = function(){
  // ...原有刷新逻辑...
};
btnArea.appendChild(newsBtn);

// 公告刷新按钮
var annBtn = document.createElement('button');
annBtn.title = '刷新公告';
annBtn.style.cssText = '...同上样式，颜色微调...';
annBtn.innerHTML = '⟳ 公告 <span id="annTime" style="font-size:10px;font-weight:400"></span>';
annBtn.onclick = function(){
  annBtn.innerHTML = '⟳ ⟳';
  fetch('/api/refresh-announcements', {method:'POST'}).then(function(r){return r.json();}).then(function(d){
    annBtn.innerHTML = '⟳ 公告 <span id="annTime" style="font-size:10px;font-weight:400"></span>';
    if(window.location.hash.startsWith('#/announcements')) route(); // 刷新视图
    updateRefreshTimes();
  });
};
btnArea.appendChild(annBtn);

// 将 btnArea 加入 brand 区域
```

并添加 `updateRefreshTimes` 函数：

```javascript
function updateRefreshTimes(){
  fetch('/api/last-refresh').then(function(r){return r.json();}).then(function(d){
    var nt = document.getElementById('newsTime');
    var at = document.getElementById('annTime');
    if(nt) nt.textContent = d.news ? d.news.slice(5,16) : '';
    if(at) at.textContent = d.announcements ? d.announcements.slice(5,16) : '';
  }).catch(function(){});
}
```

在 `boot()` 最后调用 `updateRefreshTimes()`，并设定时器每分钟更新一次：

```javascript
updateRefreshTimes();
setInterval(updateRefreshTimes, 60000);
```

- [ ] **Step 2: 需要精确找到原有刷新按钮代码并替换。读取当前 index.html 中 brand 区域代码。**

```bash
cd /Users/henry/Documents/Investment/investment-news
grep -n "⟳" index.html
```

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add separate refresh buttons for news and announcements with timestamps"
```
