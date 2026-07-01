#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_announcements.py —— 公告关键词评分引擎。
纯规则匹配,无需 LLM,零费用,瞬间完成。
"""
import json, os, sys, time, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_FILE = os.path.join(ROOT, "data_announcements.js")

# 评分规则: (关键词列表, 分数, 分类, 情感)
# 注意: 靠前的规则优先级更高(先匹配先得)
RULES = [
    # === 9-10 分: 重大事项 ===
    (["重大资产重组", "重组上市", "借壳上市", "重组报告书", "发行股份购买资产"], 9, "资产重组", "中性"),
    (["退市风险", "终止上市", "被宣告破产", "被法院受理破产"], 10, "处罚监管", "消极"),
    (["被立案调查", "被证监会立案", "收到立案"], 9, "处罚监管", "消极"),
    (["董事长辞职", "董事长变更", "执行董事辞职", "独立董事辞职", "独立董事变更"], 9, "人事变动", "中性"),
    (["董事会换届", "高管换届", "董监高换届"], 9, "人事变动", "中性"),
    (["董事辞职"], 7, "人事变动", "中性"),

    # === 7-8 分: 重要事项 ===
    (["业绩预告", "业绩快报"], 8, "业绩报告", "中性"),
    (["净利润", "归母净利润", "扭亏为盈", "盈利预增"], 7, "业绩报告", "积极"),
    (["亏损", "预亏", "业绩下滑", "净利润下降"], 7, "业绩报告", "消极"),
    (["增持", "举牌"], 7, "增减持", "积极"),
    (["减持"], 7, "增减持", "消极"),
    (["中标", "重大合同", "战略合作", "签订合同"], 7, "重大合同", "积极"),
    (["监管函", "警示函", "责令改正", "出具警示"], 7, "处罚监管", "消极"),
    (["处罚", "罚款"], 7, "处罚监管", "消极"),
    (["董事会说明交易是否构成重大资产重组", "说明本次交易是否构成"], 7, "资产重组", "中性"),
    (["股份被轮候冻结", "股份被冻结", "股份被质押"], 7, "处罚监管", "消极"),
    (["ST", "退市", "*ST"], 7, "处罚监管", "消极"),

    # === 5-6 分: 一般事项 ===
    (["可转债", "可转换", "提前赎回"], 6, "融资股权", "中性"),
    (["定增", "非公开发行", "配股"], 6, "融资股权", "中性"),
    (["股权激励", "限制性股票", "股票期权"], 6, "融资股权", "中性"),
    (["对外担保", "提供担保"], 6, "公司治理", "中性"),
    (["诉讼", "仲裁", "被起诉"], 6, "诉讼仲裁", "消极"),
    (["重组进展", "重组公告"], 6, "资产重组", "中性"),
    (["回购", "股份回购", "回购注销"], 6, "增减持", "积极"),
    (["分红", "派息", "送股", "转增", "利润分配"], 5, "分红送转", "积极"),
    (["权益分派", "分红派息"], 5, "分红送转", "积极"),
    (["募集资金", "募投项目"], 5, "融资股权", "中性"),
    (["延期", "延期回复", "延期披露"], 5, "公司治理", "中性"),

    # === 5 分兜底: 其他有信息量的公告 ===
    (["辞职", "离职"], 5, "人事变动", "中性"),
    (["股东会", "股东大会", "决议公告", "通知公告"], 5, "公司治理", "中性"),
    (["董事会决议", "监事会决议"], 5, "公司治理", "中性"),
    (["年报", "半年报", "季报", "年度报告", "半年度报告", "季度报告"], 5, "业绩报告", "中性"),
    (["审计报告", "财务报表", "财务报告"], 5, "业绩报告", "中性"),
    (["回复", "问询函", "关注函", "问询"], 5, "处罚监管", "中性"),
    (["停牌", "复牌"], 5, "公司治理", "中性"),
    (["质押", "解除质押", "股份质押"], 5, "融资股权", "中性"),
    (["异常波动", "股价异动"], 5, "公司治理", "中性"),
    (["政府补助", "资产减值", "计提减值"], 5, "业绩报告", "中性"),
]

# 情感修正(在关键词匹配后,根据情感词调整标签)
SENTIMENT_POS = ["增长", "增持", "中标", "盈利", "利润", "分红", "回购", "扭亏", "突破", "成功"]
SENTIMENT_NEG = ["亏损", "下降", "减持", "立案", "处罚", "冻结", "风险", "退市", "诉讼", "仲裁", "违约", "逾期"]


def _score_item(title):
    """基于标题关键词给公告打分,返回 (score, category, sentiment)"""
    title_lower = title.lower()
    for keywords, score, category, sentiment in RULES:
        for kw in keywords:
            if kw in title:
                # 情感微调:根据关键词修正
                final_sent = sentiment
                for pw in SENTIMENT_POS:
                    if pw in title:
                        final_sent = "积极"
                for nw in SENTIMENT_NEG:
                    if nw in title and final_sent != "积极":
                        final_sent = "消极"
                return score, category, final_sent
    return 0, "", ""


def process_items(items, exchange_name):
    """关键词评分:对每条公告打分,score<5 丢弃"""
    if not items:
        return items
    result = []
    for it in items:
        title = it.get("title", "")
        summary = it.get("summary", "") or ""
        score, category, sentiment = _score_item(title + " " + summary)
        if score < 5:
            continue
        it["score"] = score
        it["hot"] = score >= 7
        it["category"] = category
        it["sentiment"] = sentiment
        it["summary_zh"] = it.get("summary", "")[:30] or title[:30]
        result.append(it)
    return result


def main():
    if not os.path.exists(DATA_FILE):
        print("data_announcements.js not found", file=sys.stderr)
        return
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        txt = f.read()
    data = json.loads(txt[txt.index("{"):txt.rindex("}") + 1])

    total_processed = 0
    total_hot = 0
    for ind in data["industries"]:
        if not ind["items"]:
            continue
        n_before = len(ind["items"])
        ind["items"] = process_items(ind["items"], ind["name"])
        ind["total"] = len(ind["items"])
        hot = sum(1 for it in ind["items"] if it.get("hot"))
        total_hot += hot
        total_processed += ind["total"]
        print("  %s: %d → %d items (%d hot)" % (ind["name"], n_before, ind["total"], hot))

    data["stats"]["sh"] = data["industries"][0]["total"]
    data["stats"]["sz"] = data["industries"][1]["total"]
    data["stats"]["hk"] = data["industries"][2]["total"]
    data["stats"]["hot"] = total_hot
    data["stats"]["total"] = sum(ind["total"] for ind in data["industries"])
    data["fetch_time"] = time.strftime("%Y-%m-%dT%H:%M:%S")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        f.write("window.ANNOUNCEMENTS = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    print("digest_announcements done: %d items, %d hot" % (total_processed, total_hot))


if __name__ == "__main__":
    main()
