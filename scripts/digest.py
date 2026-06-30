#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest.py —— AI 要点层 + DeepL 翻译。读 ../data.js,对每个行业:
1) LLM 生成 3-5 条「今日要点」
2) DeepL 批量翻译标题和摘要为中文
写回 data.js。
纯标准库。
"""
import json, os, re
from concurrent.futures import ThreadPoolExecutor
import llm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOPN = 16
WORKERS = 3

CFG = {"provider": "claude-cli"}
_USE_DEEPL = False  # main 中根据配置设置

# 两套提示词: LLM全做 vs LLM仅要点
SYS_FULL = ("你是中文行业新闻分析助手。给你某行业最近的新闻列表(每条带序号和简介),请做:\n"
            "1) 提炼 3-5 条「今日要点」:聚合最重要的行业动向,每条不超过 40 字,可合并同类、突出数字/公司/趋势,客观陈述。"
            "每条要点用 refs 标注它主要来自哪几条新闻的序号(用于跳转原文,至少 1 个)。\n"
            "2) 给每条新闻一个简洁准确的中文标题翻译;若原文已是中文则原样返回。\n"
            "3) 把每条新闻的简介(description/summary)翻译成中文,即使原文已是中文也请原样填入 summary_zh。\n"
            "输出 JSON,不要任何解释或代码块标记。格式:\n"
            '{"points":[{"t":"要点1","refs":[0,3]}],"items":[{"i":0,"zh":"中文标题","summary_zh":"中文简介"}]}')

SYS_POINTS = ("你是中文行业新闻分析助手。给你某行业最近的新闻列表(每条带序号和简介),请做:\n"
              "提炼 3-5 条「今日要点」:聚合最重要的行业动向,每条不超过 40 字,可合并同类、突出数字/公司/趋势,客观陈述。"
              "每条要点用 refs 标注它主要来自哪几条新闻的序号(用于跳转原文,至少 1 个)。\n"
              "只输出 JSON,不要任何解释或代码块标记。格式:\n"
              '{"points":[{"t":"要点1","refs":[0,3]}]}')

def _has_chinese(s):
    return bool(re.search(r'[\u4e00-\u9fff]', s)) if s else False

def _llm(user):
    try:
        sys_prompt = SYS_POINTS if _USE_DEEPL else SYS_FULL
        return llm.call(sys_prompt, user, CFG)
    except Exception:
        return ""

def extract_json(s):
    if not s: return None
    a, b = s.find("{"), s.rfind("}")
    if a < 0 or b < 0: return None
    try: return json.loads(s[a:b+1])
    except Exception: return None

def process(ind):
    if ind.get("points") and all(it.get("summary_zh") for it in ind["items"]):
        return ind
    items = ind["items"][:TOPN]
    if not items:
        ind["points"] = []; return ind

    # --- LLM 提炼要点 ---
    lines = ["行业:%s" % ind["name"], "新闻:"]
    for i, it in enumerate(items):
        summary = (it.get("summary") or "")[:100]
        lines.append("%d. %s (%s) | %s" % (i, it["title"], it.get("source",""), summary))
    user = "\n".join(lines)
    d = extract_json(_llm(user))
    if not d:
        d = extract_json(_llm(user))
    if d:
        pts = []
        for p in d.get("points", [])[:5]:
            if isinstance(p, dict):
                t = (p.get("t") or "").strip()
                url = ""
                for r in p.get("refs", []):
                    if isinstance(r, int) and 0 <= r < len(items) and items[r].get("url"):
                        url = items[r]["url"]; break
                if t: pts.append({"t": t, "url": url})
            elif isinstance(p, str) and p.strip():
                pts.append({"t": p.strip(), "url": ""})
        ind["points"] = pts

        if _USE_DEEPL:
            # DeepL 模式: LLM 只返回要点,翻译由 DeepL 完成
            titles = [it.get("title", "") for it in items]
            summaries = [it.get("summary", "") for it in items]
            all_texts = titles + summaries
            need_translate = [i for i, t in enumerate(all_texts) if not _has_chinese(t) and t.strip()]
            if need_translate:
                texts_to_translate = [all_texts[i] for i in need_translate]
                translated = llm.translate_deepl(texts_to_translate, "ZH", CFG)
                for idx_t, orig_idx in enumerate(need_translate):
                    if idx_t < len(translated) and translated[idx_t]:
                        all_texts[orig_idx] = translated[idx_t]
            n = len(items)
            for i, it in enumerate(items):
                it["zh"] = all_texts[i] if not _has_chinese(it.get("title","")) else it["title"]
                if i < n:
                    ts = all_texts[n + i] if (n + i) < len(all_texts) else ""
                    if ts: it["summary_zh"] = ts
        else:
            # LLM 模式: LLM 返回要点+翻译
            zh = {x.get("i"): x.get("zh","") for x in d.get("items",[]) if isinstance(x, dict)}
            szh = {x.get("i"): x.get("summary_zh","") for x in d.get("items",[]) if isinstance(x, dict)}
            for i, it in enumerate(items):
                it["zh"] = zh.get(i, "")
                if szh.get(i):
                    it["summary_zh"] = szh[i]
    else:
        ind["points"] = []

    ind["items"] = items
    return ind

def main():
    global CFG, _USE_DEEPL
    CFG = llm.load_config(ROOT)
    trans_mode = CFG.get("translation", "llm")
    _USE_DEEPL = (trans_mode == "deepl" and bool(CFG.get("deepl", {}).get("api_key") or os.environ.get("DEEPL_API_KEY", "")))
    print("大模型 provider:", CFG.get("provider", "claude-cli"))
    print("翻译模式:", "DeepL" if _USE_DEEPL else "LLM")

    p = os.path.join(ROOT, "data.js")
    txt = open(p, encoding="utf-8").read()
    data = json.loads(txt[txt.index("{"):txt.rindex("}")+1])
    inds = data["industries"]
    print("对 %d 个行业生成 AI 要点+翻译(%d 并发)…" % (len(inds), WORKERS))
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(process, inds))
    data["has_ai"] = True
    with open(p, "w", encoding="utf-8") as f:
        f.write("// data.js —— 含 AI 要点+中文翻译(LLM要点 + DeepL翻译)。\n")
        f.write("window.DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    for ind in inds:
        n = len(ind.get("points",[])); z = sum(1 for it in ind["items"] if it.get("zh"))
        s = sum(1 for it in ind["items"] if it.get("summary_zh"))
        print("  %-16s 要点 %d 条 · 翻译 %d/%d · 摘要翻译 %d" % (ind["name"], n, z, len(ind["items"]), s))

if __name__ == "__main__":
    main()
