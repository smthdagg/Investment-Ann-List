#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_announcements.py —— 公告 NLP 分析(情感/评分/分类/摘要)。复用 llm.py。"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import llm

DATA_FILE = os.path.join(ROOT, "data_announcements.js")
TOPN = 60   # 每所最多处理 N 条(最新的)
WORKERS = 3

SYS = ("你是一个A股和港股上市公告分析专家。给你一批公告请逐条分析，返回JSON。\n"
       "分析内容:\n"
       "1) summary_zh: 一句话中文摘要(≤30字)\n"
       "2) category: 按此分类 [重大合同, 资产重组, 人事变动, 处罚监管, 业绩报告, 融资股权, 增减持, 诉讼仲裁, 公司治理, 分红送转]\n"
       "3) sentiment: 情感倾向 [积极, 消极, 中性]\n"
       "4) score: 重要性评分 1-10,严格按以下标准:\n"
       "   9-10分: 重大资产重组/借壳上市、退市风险、董事长/执行董事/独立董事变更、被立案调查\n"
       "   7-8分:  业绩±50%变化、大额合同≥10亿、大额增减持≥5%、质押≥50%、处罚监管函、董事会说明交易是否构成重大资产重组(此条至少7分)\n"
       "   5-6分:  可转债发行、定增配股、股权激励、对外担保、诉讼仲裁、重组进展公告\n"
       "   低于5分: 丢弃不展示\n"
       "输出格式:\n"
       '{"items":[{"i":0,"summary_zh":"...","category":"...","sentiment":"...","score":...}]}')


def process_items(items, exchange_name):
    """分析一批公告(取最新 TOPN 条)"""
    if not items:
        return items
    items = items[:TOPN]
    # 已有分析结果则跳过
    if all(it.get("score") for it in items):
        return items
    lines = ["交易所:" + exchange_name, "公告:"]
    for i, it in enumerate(items):
        lines.append("%d. [%s] %s | %s" % (i, it.get("code", ""), it.get("title", ""), it.get("date", "")))
    user = "\n".join(lines)
    cfg = llm.load_config(ROOT)
    try:
        resp = llm.call(SYS, user, cfg)
        d = _extract_json(resp)
        if not d:
            resp = llm.call(SYS, user, cfg)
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
        text = text[s:e + 1]
    try:
        return json.loads(text)
    except:
        return None


def main():
    # 读数据
    if not os.path.exists(DATA_FILE):
        print("data_announcements.js not found", file=sys.stderr)
        return
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        txt = f.read()
    data = json.loads(txt[txt.index("{"):txt.rindex("}") + 1])

    total_processed = 0
    total_hot = 0
    # 处理沪深港股
    for ind in data["industries"]:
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
