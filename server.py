#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""server.py —— 本地看板服务 + 刷新接口(纯标准库)。
- 静态服务整个 investment-news 目录(看板、data、脚本)
- POST/GET /api/refresh → 跑 scripts/fetch.py(抓取+红线+最近N天) 再跑 scripts/digest.py
  (用 llm.config.json 配的大模型出「今日要点」+翻译),完成后返回 JSON。前端按钮转圈等它。
跑法: python3 server.py [port]   默认 8793
"""
import os, sys, json, subprocess, time, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8793

# 刷新并发锁:同一时刻只允许一个 refresh / refresh-announcements 跑
# (fetch.py + digest.py 耗时 2-3 分钟;并发刷新会同时写 data.js 产生竞态,
#  且大量并发 LLM 调用触发 API 限流 -> 要点为空 + 浪费 token)
_refresh_lock = threading.Lock()
_refresh_state = {"news": False, "ann": False}  # 各自的"正在刷新"标记


def child_env():
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    # 保证子进程能找到 claude(订阅模式)
    extra = "/opt/homebrew/bin:/usr/local/bin:" + os.path.expanduser("~/.local/bin")
    env["PATH"] = extra + ":" + env.get("PATH", "")
    return env


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=HERE, **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        # 防止浏览器缓存动态数据文件和 HTML(确保刷新后总是拿到最新数据)
        if self.path.endswith('.js') and ('/api/' not in self.path):
            self.send_header('Cache-Control', 'no-cache, must-revalidate')
        elif self.path.endswith('.html') or self.path == '/' or self.path.endswith('/'):
            self.send_header('Cache-Control', 'no-cache, must-revalidate')
        super().end_headers()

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

    def _refresh_announcements(self):
        # 并发保护:已有公告刷新在跑就拒绝,避免重复 LLM 调用 + 竞态写文件
        if _refresh_state["ann"]:
            body = json.dumps({"ok": False, "busy": True,
                               "error": "公告刷新正在进行中，请等待当前刷新完成（约2-3分钟）。"},
                              ensure_ascii=False).encode("utf-8")
            self.send_response(409)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return
        _refresh_state["ann"] = True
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
            else:
                with open(os.path.join(HERE, ".last_refresh_ann"), "w") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M:%S"))
            code = 200 if ok else 500
        except Exception as e:
            payload, code = {"ok": False, "error": str(e)}, 500
        finally:
            _refresh_state["ann"] = False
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
        if not ann_ts:
            try:
                with open(os.path.join(HERE, "data_announcements.js"), "r", encoding="utf-8") as f:
                    txt = f.read()
                d = json.loads(txt[txt.index("{"):txt.rindex("}") + 1])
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

    def _event_rules(self):
        """返回/保存沪深+港股事件规则"""
        if self.command == "POST":
            return self._save_event_rules()
        try:
            path = os.path.join(HERE, "event_rules.json")
            if os.path.exists(path):
                return self._serve_json(path)
            # 回退:从 digest_announcements 导入硬编码规则
            sys.path.insert(0, os.path.join(HERE, "scripts"))
            import importlib
            da = importlib.import_module("digest_announcements")
            rules = {"cn": da.CN_EVENTS, "hk": da.HK_EVENTS}
            body = json.dumps(rules, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            self._send_error(str(e))

    def _save_event_rules(self):
        """保存事件规则到 event_rules.json"""
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            path = os.path.join(HERE, "event_rules.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            body = json.dumps({"ok": True}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            self._send_error(str(e))

    def _refresh(self):
        # 并发保护:已有新闻刷新在跑就拒绝,避免重复 LLM 调用 + 竞态写 data.js
        # (fetch.py 抓104源 + digest.py 12行业LLM,全程2-3分钟;并发会触发API限流
        #  -> 要点为空,且多次刷新白白烧 token)
        if _refresh_state["news"]:
            body = json.dumps({"ok": False, "busy": True,
                               "error": "新闻刷新正在进行中，请等待当前刷新完成（约2-3分钟）。"},
                              ensure_ascii=False).encode("utf-8")
            self.send_response(409)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return
        _refresh_state["news"] = True
        try:
            py = sys.executable
            env = child_env()
            r1 = subprocess.run([py, "scripts/fetch.py"], cwd=HERE, env=env,
                                capture_output=True, text=True, timeout=600)
            r2 = subprocess.run([py, "scripts/digest.py"], cwd=HERE, env=env,
                                capture_output=True, text=True, timeout=1200)
            ok = (r2.returncode == 0 and r1.returncode == 0)
            payload = {"ok": ok, "fetch": (r1.stdout or "")[-500:], "digest": (r2.stdout or "")[-500:]}
            if not ok:
                payload["error"] = ((r2.stderr or "") + (r1.stderr or ""))[-500:]
            else:
                with open(os.path.join(HERE, ".last_refresh"), "w") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M:%S"))
            code = 200 if ok else 500
        except Exception as e:
            payload, code = {"ok": False, "error": str(e)}, 500
        finally:
            _refresh_state["news"] = False
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path.startswith("/api/refresh-announcements"):
            return self._refresh_announcements()
        if self.path.startswith("/api/refresh"):
            return self._refresh()
        if self.path == "/api/sources":
            return self._save_json(os.path.join(HERE, "sources.json"))
        if self.path == "/api/llm-config":
            return self._save_json(os.path.join(HERE, "llm.config.json"))
        if self.path == "/api/event-rules":
            return self._event_rules()
        self.send_error(404)

    def do_GET(self):
        if self.path.startswith("/api/refresh-announcements"):
            return self._refresh_announcements()
        if self.path.startswith("/api/refresh"):
            return self._refresh()
        if self.path == "/api/sources":
            return self._serve_json(os.path.join(HERE, "sources.json"))
        if self.path == "/api/llm-config":
            return self._serve_json(os.path.join(HERE, "llm.config.json"))
        if self.path == "/api/check-claude":
            return self._check_claude()
        if self.path == "/api/last-refresh":
            return self._last_refresh()
        if self.path == "/api/event-rules":
            return self._event_rules()
        return super().do_GET()


if __name__ == "__main__":
    print("看板服务已启动: http://localhost:%d/index.html   (Ctrl+C 停止)" % PORT)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
