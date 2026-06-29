# 后台管理 & 总看板 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新增三个功能模块：总看板（聚合所有赛道今日要点）、数据源管理（界面增删改 RSS 源）、LLM 管理（切换服务商/Key/模型）

**Architecture:** Hash 路由 SPA，在 `index.html` 中通过 `#/overview`、`#/sector/*`、`#/admin` 切换视图；`server.py` 新增 5 个 REST API 用于读写 `sources.json` 和 `llm.config.json`

**Tech Stack:** 纯 JavaScript（前端）+ Python 标准库（后端），无第三方依赖

---

## File Structure

| 文件 | 改动类型 | 职责 |
|------|---------|------|
| `server.py` | Modify | 新增 5 个 API handler (GET/POST /api/sources, GET/POST /api/llm-config, GET /api/check-claude) |
| `index.html` | Modify | 新增 hash 路由 + 总看板视图 + 后台管理视图（数据源管理 Tab + LLM 管理 Tab） |

---

### Task 1: 后端 API — `/api/sources` 读写 sources.json

**Files:**
- Modify: `server.py` (do_GET 和 do_POST 中新增路由)

**背景：** 现有 `server.py` 的 `do_GET()` 中 `if self.path.startswith("/api/refresh")` 拦截了刷新请求。需要在 `do_GET` 和 `do_POST` 中增加对 `/api/sources` 的处理。

- [ ] **Step 1: 修改 server.py，添加 GET /api/sources**

在 `do_GET` 方法中，在 refresh 处理之后、`super().do_GET()` 之前新增分支：

```python
def do_GET(self):
    if self.path.startswith("/api/refresh"):
        return self._refresh()
    if self.path == "/api/sources":
        return self._serve_json(os.path.join(HERE, "sources.json"))
    if self.path == "/api/llm-config":
        return self._serve_json(os.path.join(HERE, "llm.config.json"))
    if self.path == "/api/check-claude":
        return self._check_claude()
    return super().do_GET()
```

添加 `_serve_json` 和 `_check_claude` 辅助方法：

```python
def _serve_json(self, path):
    try:
        data = json.load(open(path, encoding="utf-8"))
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)
    except Exception as e:
        self._send_error(str(e))

def _send_error(self, msg):
    body = json.dumps({"ok": False, "error": msg}, ensure_ascii=False).encode("utf-8")
    self.send_response(500)
    self.send_header("Content-Type", "application/json; charset=utf-8")
    self.send_header("Content-Length", str(len(body)))
    self.end_headers()
    self.wfile.write(body)

def _check_claude(self):
    import shutil
    found = shutil.which("claude") is not None
    body = json.dumps({"found": found}, ensure_ascii=False).encode("utf-8")
    self.send_response(200)
    self.send_header("Content-Type", "application/json; charset=utf-8")
    self.send_header("Content-Length", str(len(body)))
    self.send_header("Access-Control-Allow-Origin", "*")
    self.end_headers()
    self.wfile.write(body)
```

- [ ] **Step 2: 修改 server.py，添加 POST /api/sources 和 POST /api/llm-config**

在 `do_POST` 方法中新增分支：

```python
def do_POST(self):
    if self.path.startswith("/api/refresh"):
        return self._refresh()
    if self.path == "/api/sources":
        return self._save_json(os.path.join(HERE, "sources.json"))
    if self.path == "/api/llm-config":
        return self._save_json(os.path.join(HERE, "llm.config.json"))
    self.send_error(404)
```

添加 `_save_json` 辅助方法：

```python
def _save_json(self, path):
    try:
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        body = json.dumps({"ok": True}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)
    except Exception as e:
        self._send_error(str(e))
```

- [ ] **Step 3: 重启服务并验证 API**

```bash
# 先关闭旧进程，再启动
kill $(lsof -ti:8793) 2>/dev/null; sleep 1
cd /Users/henry/Documents/Investment/investment-news && python3 server.py &
sleep 2

# 测试 GET /api/sources
curl -s http://localhost:8793/api/sources | head -c 200
# 期望: 返回 sources.json 的 JSON 内容

# 测试 GET /api/llm-config
curl -s http://localhost:8793/api/llm-config | head -c 200
# 期望: 返回 llm.config.json 的 JSON 内容

# 测试 GET /api/check-claude
curl -s http://localhost:8793/api/check-claude
# 期望: {"found":true} 或 {"found":false}

# 测试 POST /api/sources (回写)
curl -s -X POST http://localhost:8793/api/sources -H "Content-Type: application/json" -d "$(curl -s http://localhost:8793/api/sources)"
# 期望: {"ok":true}
```

- [ ] **Step 4: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add server.py
git commit -m "feat: add admin API endpoints (sources, llm-config, check-claude)"
```

---

### Task 2: 前端 — Hash 路由 + 侧边栏调整

**Files:**
- Modify: `index.html`

**背景：** 当前 `index.html` 的 `boot()` 函数直接渲染第一个赛道。需要改为基于 `window.location.hash` 渲染对应视图。新增三个视图：总看板 (`#/overview`)、赛道 (`#/sector/:key`)、后台管理 (`#/admin`)。

- [ ] **Step 1: 在 boot() 函数中增加 hash 路由分发**

在 `boot()` 函数尾部，将原来直接 `if(active) setActive(active);` 改为 hash 路由派发：

```javascript
// --- hash 路由 ---
function route(){
  var hash = window.location.hash || '#/overview';
  if(hash.startsWith('#/sector/')){
    var key = hash.replace('#/sector/','');
    var ind = inds.find(function(x){return x.key===key;});
    if(ind){ setActive(key); return; }
  }
  if(hash === '#/admin'){ renderAdmin(); return; }
  renderOverview();  // 默认 #/overview
}

// hashchange 监听
window.addEventListener('hashchange', route);

// 启动路由
route();
```

同时把原来 `if(active) setActive(active);` 这行删除。

- [ ] **Step 2: 修改侧边栏，新增"总看板"和"后台管理"入口**

在 nav 的 HTML 结构中，在内联 `nav-label` 之后、"赛道列表"之前插入总看板项：

```javascript
// 在 `inds.forEach(...)` 之前添加"总看板"
var ovItem = document.createElement('div');
ovItem.className = 'nav-item';
ovItem.dataset.key = '__overview';
ovItem.innerHTML = '<span class="dot" style="background:hsl(var(--primary))">●</span>'
  + '<span class="nm" style="font-weight:600">总看板</span>'
  + '<span class="cnt">●</span>';
ovItem.onclick = function(){ window.location.hash = '#/overview'; };
nav.appendChild(ovItem);

// 分隔
var sep = document.createElement('div');
sep.style.cssText = 'height:1px;background:hsl(var(--border));margin:6px 12px;';
nav.appendChild(sep);
```

在 footer 之前添加"后台管理"入口。在 `document.getElementById('foot').innerHTML = ...` 之前插入：

```javascript
// 后台管理入口
var adminItem = document.createElement('div');
adminItem.className = 'nav-item';
adminItem.dataset.key = '__admin';
adminItem.innerHTML = '<span class="nm" style="font-weight:600">⚙ 后台管理</span>';
adminItem.onclick = function(){ window.location.hash = '#/admin'; };
nav.appendChild(adminItem);
```

调整 `setActive` 函数，让它能正确处理 `__overview` 和 `__admin` 特殊 key：

```javascript
function setActive(key){
  active = key;
  var ind = inds.find(function(x){return x.key===key;});
  document.querySelectorAll('.nav-item').forEach(function(n){
    var on = n.dataset.key===key;
    n.classList.toggle('active', on);
    if(ind && on){
      n.style.background = hexA(ind.accent,0.12);
      n.querySelector('.nm').style.color = ind.accent;
    } else {
      n.style.background = '';
      if(n.dataset.key === '__overview' || n.dataset.key === '__admin'){
        n.querySelector('.nm').style.color = on ? 'hsl(var(--foreground))' : '';
      }
    }
  });
  // 只有普通赛道才渲染 main
  if(ind) renderMain(ind);
}
```

- [ ] **Step 3: 刷新页面验证侧边栏变化**

浏览器打开 http://localhost:8793/index.html#/overview 查看侧边栏出现"总看板"和"后台管理"。

- [ ] **Step 4: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add hash routing and sidebar entries for overview & admin"
```

---

### Task 3: 前端 — 总看板视图 (renderOverview)

**Files:**
- Modify: `index.html`

**背景：** `renderOverview()` 函数渲染所有赛道的 AI 今日要点卡片。数据来自 `window.DATA.industries` 中每个 industry 的 `points[]` 字段。

- [ ] **Step 1: 实现 renderOverview 函数**

在 `boot()` 函数中添加 `renderOverview`：

```javascript
function renderOverview(){
  document.getElementById('head').innerHTML =
    '<div class="ttl"><span class="bdg" style="background:hsl(var(--primary)/.14);color:hsl(var(--primary))">●</span>'
    + '<h1>总看板</h1></div>'
    + '<div class="sub">共 <b>'+(D.stats?D.stats.total_sources:'–')+'</b> 个信息源 · <b>'+inds.length+'</b> 赛道 · AI 今日要点汇总</div>';
  
  var board = document.getElementById('board');
  var html = '<div class="list" style="max-width:1400px">';
  
  inds.forEach(function(ind){
    var ac = ind.accent;
    var pts = ind.points || [];
    var ptsHtml = '';
    if(pts.length){
      ptsHtml = pts.map(function(p){
        var t = (typeof p === 'string') ? p : (p.t||'');
        var url = (p && typeof p === 'object') ? (p.url||'') : '';
        var jump = url ? '<a class="dj" href="'+url+'" target="_blank" rel="noopener" title="跳转原文" style="color:'+ac+'">↗</a>' : '';
        return '<li><span class="b" style="background:'+ac+'"></span><span class="pt">'+esc(t)+'</span>'+jump+'</li>';
      }).join('');
    } else {
      ptsHtml = '<li style="opacity:.5;font-style:italic;font-size:13px">暂无今日要点</li>';
    }
    
    html += '<div class="digest" style="border-color:'+hexA(ac,0.30)+';background:'+hexA(ac,0.06)+';margin:0 0 14px 0">'
      + '<div class="dh"><span style="color:'+ac+'">✦ '+ind.name+'</span> 今日要点'
      + '<span class="dn">('+ind.total+' 个源 · '+ind.items.length+' 条)</span></div>'
      + '<ul>' + ptsHtml + '</ul>'
      + '<div style="margin-top:10px"><a href="#/sector/'+ind.key+'" style="color:'+ac+';font-size:13px;text-decoration:none;font-weight:600" '
      + 'onmouseover="this.style.textDecoration=\'underline\'" onmouseout="this.style.textDecoration=\'none\'">'
      + '查看全部 ' + ind.name + ' →</a></div>'
      + '</div>';
  });
  
  html += '</div>';
  board.className = '';
  board.innerHTML = html;
  
  // 高亮侧边栏
  document.querySelectorAll('.nav-item').forEach(function(n){
    var on = n.dataset.key==='__overview';
    n.classList.toggle('active', on);
    n.style.background = on ? 'hsl(var(--muted))' : '';
    if(on) n.querySelector('.nm').style.color = 'hsl(var(--foreground))';
  });
}
```

- [ ] **Step 2: 验证总看板**

浏览器打开 http://localhost:8793/index.html#/overview，应看到每个赛道一张 AI 要点卡片，底部有"查看全部 →"链接。

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add overview dashboard showing all sectors' AI key points"
```

---

### Task 4: 前端 — 后台管理视图框架 (renderAdmin + Tab 切换)

**Files:**
- Modify: `index.html`

**背景：** `renderAdmin()` 渲染后台管理页面，包含"数据源管理"和"LLM 管理"两个 Tab。

- [ ] **Step 1: 实现 renderAdmin 函数和 Tab 框架**

在 `boot()` 函数中添加 `renderAdmin`：

```javascript
function renderAdmin(){
  document.getElementById('head').innerHTML =
    '<div class="ttl"><span class="bdg" style="background:hsl(var(--muted));color:hsl(var(--muted-foreground))">⚙</span>'
    + '<h1>后台管理</h1></div>'
    + '<div class="sub">管理数据源和 LLM 配置</div>';
  
  var board = document.getElementById('board');
  board.className = '';
  board.innerHTML = ''
    + '<div style="padding:16px 30px 60px;max-width:1280px">'
    + '  <div style="display:flex;gap:0;margin-bottom:20px;border-bottom:2px solid hsl(var(--border))">'
    + '    <button class="adm-tab" data-tab="sources" style="background:transparent;border:none;padding:10px 20px;cursor:pointer;font-size:14px;font-weight:600;color:hsl(var(--muted-foreground));border-bottom:2px solid transparent;margin-bottom:-2px">📡 数据源管理</button>'
    + '    <button class="adm-tab" data-tab="llm" style="background:transparent;border:none;padding:10px 20px;cursor:pointer;font-size:14px;font-weight:600;color:hsl(var(--muted-foreground));border-bottom:2px solid transparent;margin-bottom:-2px">🤖 LLM 管理</button>'
    + '  </div>'
    + '  <div id="admContent"></div>'
    + '</div>';
  
  // Tab 切换
  document.querySelectorAll('.adm-tab').forEach(function(btn){
    btn.onclick = function(){
      document.querySelectorAll('.adm-tab').forEach(function(b){
        b.style.color = 'hsl(var(--muted-foreground))';
        b.style.borderBottomColor = 'transparent';
      });
      btn.style.color = 'hsl(var(--foreground))';
      btn.style.borderBottomColor = 'hsl(var(--primary))';
      if(btn.dataset.tab === 'sources') renderSourcesTab();
      else renderLLMTab();
    };
  });
  
  // 默认激活第一个 Tab
  var firstTab = document.querySelector('.adm-tab');
  if(firstTab) firstTab.click();
  
  // 高亮侧边栏
  document.querySelectorAll('.nav-item').forEach(function(n){
    var on = n.dataset.key==='__admin';
    n.classList.toggle('active', on);
    n.style.background = on ? 'hsl(var(--muted))' : '';
    if(on) n.querySelector('.nm').style.color = 'hsl(var(--foreground))';
  });
}
```

- [ ] **Step 2: 验证后台管理页面**

浏览器打开 http://localhost:8793/index.html#/admin，应看到两个 Tab 按钮，点击切换。

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add admin page with tab navigation"
```

---

### Task 5: 前端 — 数据源管理 Tab

**Files:**
- Modify: `index.html`

**背景：** `renderSourcesTab()` 在 `#admContent` 中渲染数据源管理界面。通过 GET `/api/sources` 获取数据，支持增/删/改操作后 POST 保存。

- [ ] **Step 1: 实现 renderSourcesTab 函数**

```javascript
function renderSourcesTab(){
  fetch('/api/sources').then(function(r){ return r.json(); }).then(function(cfg){
    var html = '';
    
    // 添加表单
    html += '<div style="background:hsl(var(--card));border:1px solid hsl(var(--border));border-radius:12px;padding:16px;margin-bottom:20px">'
      + '<div style="font-weight:600;margin-bottom:12px">➕ 添加新数据源</div>'
      + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">'
      + '<input id="srcName" placeholder="名称" style="background:hsl(var(--background));border:1px solid hsl(var(--border));border-radius:8px;padding:8px 12px;font-size:13px;color:hsl(var(--foreground));outline:none">'
      + '<select id="srcHint" style="background:hsl(var(--background));border:1px solid hsl(var(--border));border-radius:8px;padding:8px 12px;font-size:13px;color:hsl(var(--foreground));outline:none">'
      + (cfg.industries || []).map(function(ind){
        return '<option value="'+ind.key+'">'+ind.name+'</option>';
      }).join('')
      + '</select>'
      + '<input id="srcUrl" placeholder="RSS URL" style="background:hsl(var(--background));border:1px solid hsl(var(--border));border-radius:8px;padding:8px 12px;font-size:13px;color:hsl(var(--foreground));outline:none;grid-column:1/-1">'
      + '</div>'
      + '<button id="addSrcBtn" style="margin-top:10px;padding:7px 18px;background:hsl(var(--primary));color:#fff;border:none;border-radius:8px;font-size:13px;font-weight:600;cursor:pointer">添加 ✓</button>'
      + '</div>';
    
    // 按赛道分组展示
    var byHint = {};
    (cfg.sources || []).forEach(function(s){
      (byHint[s.hint] = byHint[s.hint] || []).push(s);
    });
    
    (cfg.industries || []).forEach(function(ind, idx){
      var list = byHint[ind.key] || [];
      html += '<div style="background:hsl(var(--card));border:1px solid hsl(var(--border));border-radius:12px;margin-bottom:10px;overflow:hidden">'
        + '<div class="srcGrpHead" data-grp="'+ind.key+'" style="display:flex;align-items:center;gap:10px;padding:12px 16px;cursor:pointer;user-select:none;font-weight:600;font-size:14px;color:'+ind.accent+'">'
        + '<span style="width:9px;height:9px;border-radius:50%;background:'+ind.accent+'"></span>'
        + '<span>'+ind.name+'</span>'
        + '<span style="font-size:12px;color:hsl(var(--muted-foreground));font-weight:400">('+list.length+' 个源)</span>'
        + '<span style="margin-left:auto;transition:transform .2s">▼</span>'
        + '</div>'
        + '<div class="srcGrpBody" data-grp="'+ind.key+'" style="'+(idx===0?'':'display:none')+'">';
      
      if(!list.length){
        html += '<div style="padding:12px 16px;color:hsl(var(--muted-foreground));font-size:13px;font-style:italic">暂无数据源</div>';
      } else {
        html += list.map(function(s, si){
          return '<div class="srcRow" data-hint="'+s.hint+'" data-idx="'+si+'" style="display:flex;align-items:center;gap:10px;padding:9px 16px;border-top:1px solid hsl(var(--border));font-size:13px">'
            + '<span class="srcName" style="min-width:140px;font-weight:500;color:hsl(var(--foreground))">'+esc(s.name)+'</span>'
            + '<span class="srcType" style="font-family:monospace;font-size:11px;color:hsl(var(--muted-foreground));min-width:36px">rss</span>'
            + '<span class="srcUrl" style="flex:1;color:hsl(var(--muted-foreground));overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px">'+esc(s.url)+'</span>'
            + '<button class="srcEditBtn" style="background:transparent;border:none;cursor:pointer;padding:3px 6px;color:hsl(var(--muted-foreground));font-size:15px">✏️</button>'
            + '<button class="srcDelBtn" style="background:transparent;border:none;cursor:pointer;padding:3px 6px;color:#ef4444;font-size:15px">🗑</button>'
            + '</div>';
        }).join('');
      }
      
      html += '</div></div>';
    });
    
    document.getElementById('admContent').innerHTML = html;
    
    // 折叠展开
    document.querySelectorAll('.srcGrpHead').forEach(function(h){
      h.onclick = function(){
        var body = document.querySelector('.srcGrpBody[data-grp="'+h.dataset.grp+'"]');
        var arr = h.querySelector('span:last-child');
        if(body.style.display === 'none'){
          body.style.display = '';
          arr.style.transform = '';
        } else {
          body.style.display = 'none';
          arr.style.transform = 'rotate(-90deg)';
        }
      };
    });
    
    // 添加新源
    document.getElementById('addSrcBtn').onclick = function(){
      var name = document.getElementById('srcName').value.trim();
      var url = document.getElementById('srcUrl').value.trim();
      var hint = document.getElementById('srcHint').value;
      if(!name || !url){ alert('请填写名称和 URL'); return; }
      cfg.sources.push({name:name, hint:hint, type:"rss", url:url});
      _saveSources(cfg);
    };
    
    // 删除
    document.querySelectorAll('.srcDelBtn').forEach(function(btn){
      btn.onclick = function(e){
        e.stopPropagation();
        var row = btn.closest('.srcRow');
        var idx = parseInt(row.dataset.idx);
        var hint = row.dataset.hint;
        var sources = cfg.sources;
        var realIdx = -1;
        sources.forEach(function(s, i){
          if(s.hint === hint){
            if(idx === 0){ realIdx = i; }
            else idx--;
          }
        });
        if(realIdx >= 0 && confirm('确认删除源 "'+sources[realIdx].name+'"?')) {
          sources.splice(realIdx, 1);
          _saveSources(cfg);
        }
      };
    });
    
    // 编辑
    document.querySelectorAll('.srcEditBtn').forEach(function(btn){
      btn.onclick = function(e){
        e.stopPropagation();
        // TODO: 行内编辑实现 (简化: 弹窗修改)
        var row = btn.closest('.srcRow');
        var nameEl = row.querySelector('.srcName');
        var urlEl = row.querySelector('.srcUrl');
        var newName = prompt('修改名称:', nameEl.textContent);
        if(newName && newName.trim()){
          var newUrl = prompt('修改 URL:', urlEl.textContent);
          if(newUrl && newUrl.trim()){
            var idx = parseInt(row.dataset.idx);
            var hint = row.dataset.hint;
            var sources = cfg.sources;
            var realIdx = -1;
            var tmpIdx = idx;
            sources.forEach(function(s, i){
              if(s.hint === hint){
                if(tmpIdx === 0){ realIdx = i; }
                else tmpIdx--;
              }
            });
            if(realIdx >= 0){
              sources[realIdx].name = newName.trim();
              sources[realIdx].url = newUrl.trim();
              _saveSources(cfg);
            }
          }
        }
      };
    });
    
  }).catch(function(e){
    document.getElementById('admContent').innerHTML = '<div style="color:#ef4444">加载数据源失败: '+e+'</div>';
  });
}
```

辅助函数 `_saveSources`：

```javascript
function _saveSources(cfg){
  fetch('/api/sources', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(cfg)
  }).then(function(r){ return r.json(); }).then(function(d){
    if(d.ok){
      // 重新渲染 Tab 以刷新列表
      renderSourcesTab();
    } else {
      alert('保存失败: '+(d.error||''));
    }
  }).catch(function(e){
    alert('保存失败: '+e);
  });
}
```

- [ ] **Step 2: 验证数据源管理**

浏览器打开 http://localhost:8793/index.html#/admin，点击"数据源管理"Tab，应可看到按赛道分组的源列表、可添加新源、可删除源。

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add data source management tab with add/delete/edit"
```

---

### Task 6: 前端 — LLM 管理 Tab

**Files:**
- Modify: `index.html`

**背景：** `renderLLMTab()` 渲染 LLM 管理界面。内置 8 个服务商的预配置（base_url + 模型列表）。通过 GET `/api/llm-config` 读取当前配置，POST 保存。

- [ ] **Step 1: 实现 renderLLMTab 函数**

```javascript
function renderLLMTab(){
  // 内置预配置
  var PROVIDERS = [
    {key:"deepseek", name:"DeepSeek", base_url:"https://api.deepseek.com",
     models:["deepseek-v4-flash","deepseek-v4-pro"]},
    {key:"openai", name:"OpenAI", base_url:"https://api.openai.com/v1",
     models:["gpt-4.1","gpt-4.1-mini","gpt-4.1-nano","gpt-4o","o3","o4-mini","gpt-5"]},
    {key:"qwen", name:"通义千问 (Qwen)", base_url:"https://dashscope.aliyuncs.com/compatible-mode/v1",
     models:["qwen3.5-plus","qwen3.5-flash","qwen3-max","qwen-plus","qwen-flash"]},
    {key:"glm", name:"智谱 (GLM)", base_url:"https://open.bigmodel.cn/api/paas/v4",
     models:["glm-5.2","glm-5.1","glm-5","glm-4.7"]},
    {key:"minimax", name:"MiniMax", base_url:"https://api.minimaxi.com/v1",
     models:["MiniMax-M3","MiniMax-M2.7","MiniMax-M2.5"]},
    {key:"siliconflow", name:"硅基流动 (SiliconFlow)", base_url:"https://api.siliconflow.cn/v1",
     models:["deepseek-v4-flash","Qwen3.5-397B-A17B","GLM-5","Kimi-K2.5","MiniMax-M3","Step-3.5-Flash"]},
    {key:"openrouter", name:"OpenRouter", base_url:"https://openrouter.ai/api/v1",
     models:["deepseek/deepseek-v4-flash","openai/gpt-4.1","openai/gpt-5.5","anthropic/claude-sonnet-4.6","anthropic/claude-opus-4.8","google/gemini-3-flash-preview"]},
    {key:"claude", name:"Claude CLI (本机订阅，零成本)", base_url:"", models:[], local:true}
  ];
  
  // 从后端读取当前配置
  Promise.all([
    fetch('/api/llm-config').then(function(r){ return r.json(); }),
    fetch('/api/check-claude').then(function(r){ return r.json(); })
  ]).then(function(results){
    var cfg = results[0];
    var claudeCheck = results[1];
    var provider = cfg.provider || 'api';
    var apiCfg = cfg.api || {};
    var currentBaseUrl = apiCfg.base_url || 'https://api.deepseek.com';
    var currentKey = apiCfg.api_key || '';
    var currentModel = apiCfg.model || 'deepseek-v4-flash';
    
    // 找到匹配的服务商
    var matched = null;
    PROVIDERS.forEach(function(p){
      if(p.base_url && currentBaseUrl.startsWith(p.base_url.split('://')[1] || p.base_url)){
        matched = p;
      }
      if(p.key === 'claude' && provider === 'claude-cli') matched = p;
    });
    if(!matched) matched = PROVIDERS[0];
    var currentProviderKey = matched.key;
    
    function renderForm(selectedKey){
      var prov = PROVIDERS.find(function(p){return p.key===selectedKey;});
      var isLocal = prov && prov.local;
      var models = prov ? prov.models : [];
      
      var html = '<div style="background:hsl(var(--card));border:1px solid hsl(var(--border));border-radius:12px;padding:20px">';
      
      // 服务商选择
      html += '<div style="font-weight:600;margin-bottom:10px">LLM 服务商</div>';
      html += '<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:18px">';
      PROVIDERS.forEach(function(p){
        var sel = p.key === selectedKey;
        html += '<div class="provOpt" data-key="'+p.key+'" style="padding:8px 12px;border:2px solid '+(sel?'hsl(var(--primary))':'hsl(var(--border))')+';border-radius:8px;cursor:pointer;background:'+(sel?'hsl(var(--primary)/.08)':'')+';font-size:13px;font-weight:'+(sel?'600':'400')+';color:'+(sel?'hsl(var(--primary))':'hsl(var(--foreground))')+'">'
          + (sel?'● ':'○ ')+p.name+'</div>';
      });
      html += '</div>';
      
      if(!isLocal){
        // API Key
        html += '<div style="margin-bottom:14px">'
          + '<label style="display:block;font-size:13px;font-weight:500;margin-bottom:5px">API Key</label>'
          + '<input id="llmKey" type="password" value="'+esc(currentKey)+'" placeholder="sk-..." style="width:100%;background:hsl(var(--background));border:1px solid hsl(var(--border));border-radius:8px;padding:9px 12px;font-size:13px;color:hsl(var(--foreground));outline:none;font-family:monospace">'
          + '</div>';
        
        // 模型选择
        html += '<div style="margin-bottom:14px">'
          + '<label style="display:block;font-size:13px;font-weight:500;margin-bottom:5px">模型</label>'
          + '<select id="llmModel" style="width:100%;background:hsl(var(--background));border:1px solid hsl(var(--border));border-radius:8px;padding:9px 12px;font-size:13px;color:hsl(var(--foreground));outline:none">'
          + models.map(function(m){
            return '<option value="'+m+'"'+(m===currentModel?' selected':'')+'>'+m+'</option>';
          }).join('')
          + '</select></div>';
      } else {
        // Claude CLI 状态
        html += '<div style="padding:14px;border-radius:8px;background:hsl(var(--background));font-size:13px;margin-bottom:14px">'
          + (claudeCheck.found
            ? '<span style="color:#84cc16">✅</span> 已检测到 Claude CLI'
            : '<span style="color:#ef4444">❌</span> 未检测到 Claude CLI')
          + '<div style="margin-top:4px;color:hsl(var(--muted-foreground));font-size:12px">使用本机 Claude 订阅，零成本，无需 API Key</div>'
          + '</div>';
      }
      
      html += '<button id="saveLlmBtn" style="padding:9px 24px;background:hsl(var(--primary));color:#fff;border:none;border-radius:8px;font-size:14px;font-weight:600;cursor:pointer">保存配置 ✓</button>';
      html += '<div id="llmSaveMsg" style="margin-top:8px;font-size:13px"></div>';
      html += '</div>';
      
      document.getElementById('admContent').innerHTML = html;
      
      // 服务商选择点击
      document.querySelectorAll('.provOpt').forEach(function(el){
        el.onclick = function(){
          renderForm(el.dataset.key);
        };
      });
      
      // 保存按钮
      document.getElementById('saveLlmBtn').onclick = function(){
        var selProv = PROVIDERS.find(function(p){return p.key===selectedKey;});
        var payload = {provider: selProv.local ? 'claude-cli' : 'api'};
        if(!selProv.local){
          payload.api = {
            base_url: selProv.base_url,
            api_key: document.getElementById('llmKey').value.trim(),
            model: document.getElementById('llmModel').value
          };
        } else {
          // 保留现有 api 配置（如果有）
          payload.api = apiCfg;
        }
        
        fetch('/api/llm-config', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(payload)
        }).then(function(r){ return r.json(); }).then(function(d){
          var msg = document.getElementById('llmSaveMsg');
          if(d.ok){
            msg.style.color = '#84cc16';
            msg.textContent = '✅ 配置已保存';
          } else {
            msg.style.color = '#ef4444';
            msg.textContent = '❌ 保存失败: '+(d.error||'');
          }
        }).catch(function(e){
          var msg = document.getElementById('llmSaveMsg');
          msg.style.color = '#ef4444';
          msg.textContent = '❌ 保存失败: '+e;
        });
      };
    }
    
    renderForm(currentProviderKey);
    
  }).catch(function(e){
    document.getElementById('admContent').innerHTML = '<div style="color:#ef4444">加载 LLM 配置失败: '+e+'</div>';
  });
}
```

- [ ] **Step 2: 验证 LLM 管理**

浏览器打开 http://localhost:8793/index.html#/admin，点击"LLM 管理"Tab，应看到 8 个服务商选择，选中后 API Key 和模型下拉联动，保存按钮。

- [ ] **Step 3: 提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html
git commit -m "feat: add LLM management tab with 8 provider presets"
```

---

### Task 7: 最终集成验证

- [ ] **Step 1: 重启服务、全流程验证**

```bash
kill $(lsof -ti:8793) 2>/dev/null; sleep 1
cd /Users/henry/Documents/Investment/investment-news && python3 server.py &
sleep 2

# 验证所有 API
echo "=== GET /api/sources ===" && curl -s http://localhost:8793/api/sources | python3 -c "import sys,json; d=json.load(sys.stdin); print('OK: industries=%d, sources=%d' % (len(d.get('industries',[])), len(d.get('sources',[]))))"

echo "=== GET /api/llm-config ===" && curl -s http://localhost:8793/api/llm-config | python3 -c "import sys,json; d=json.load(sys.stdin); print('OK: provider=%s' % d.get('provider',''))"

echo "=== GET /api/check-claude ===" && curl -s http://localhost:8793/api/check-claude

echo "=== POST /api/sources roundtrip ===" && curl -s -X POST http://localhost:8793/api/sources -H "Content-Type: application/json" -d "$(curl -s http://localhost:8793/api/sources)"

echo "=== POST /api/llm-config roundtrip ===" && curl -s -X POST http://localhost:8793/api/llm-config -H "Content-Type: application/json" -d "$(curl -s http://localhost:8793/api/llm-config)"
```

所有 API 应返回正常。

- [ ] **Step 2: 在浏览器打开验证**

```bash
open http://localhost:8793/index.html#/overview
```

手动检查：
1. 总看板 — 每个赛道一张要点卡片，「查看全部 →」可跳转
2. 侧边栏 — 总看板、赛道列表、后台管理三个区域
3. 后台管理 > 数据源管理 — 增/删/改源，保存后刷新页面验证持久化
4. 后台管理 > LLM 管理 — 切换服务商，填 key 选模型，保存

- [ ] **Step 3: 最终提交**

```bash
cd /Users/henry/Documents/Investment/investment-news
git add index.html server.py
git commit -m "feat: complete admin dashboard with overview, source management, and LLM management"
```
