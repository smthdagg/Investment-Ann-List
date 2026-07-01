#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_announcements.py —— 公告事件引擎(Event Engine)。
四层架构: Regex Match → Event → Score → Signal
支持组合权重(boost)和优先级排序。
先支持沪深(简体),后续扩展港股(繁体)。
"""
import json, os, sys, time, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_FILE = os.path.join(ROOT, "data_announcements.js")

# ═══════════════════════════════════════════════
# 事件规则定义(可按需增删,无需改代码)
# ═══════════════════════════════════════════════
EVENTS = [
    # ─── 第一类: 控制权(最高权重) ───
    {
        "id": "CONTROL_CHANGE",
        "name": "控制权变更",
        "category": "治理",
        "score": 10, "signal": "GREEN", "priority": "P1",
        "regex": [
            r"控制权.{0,10}(?:变更|转让|变化)",
            r"(?:实际控制人|实控人).{0,10}(?:变更|发生变化|变更)",
            r"协议转让.{0,10}(?:股份|股权|控制权)",
            r"表决权委托",
            r"放弃表决权",
            r"一致行动人",
            r"引入战略投资者",
        ],
        "boost": [
            {"if": r"停牌", "score": 10, "signal": "GREEN"},
            {"if": r"重大资产重组", "score": 10, "signal": "GREEN"},
        ]
    },
    # ─── 第二类: 借壳/重组 ───
    {
        "id": "REORG",
        "name": "重大资产重组",
        "category": "资产重组",
        "score": 10, "signal": "GREEN", "priority": "P1",
        "regex": [
            r"借壳",
            r"反向收购",
            r"重组上市",
            r"重组预案",
            r"重大资产重组",
            r"发行股份购买资产",
            r"资产置换",
            r"吸收合并",
            r"换股吸收合并",
            r"注入资产",
            r"购买资产",
        ],
        "boost": [
            {"if": r"停牌", "score": 10, "signal": "GREEN"},
        ]
    },
    # ─── 第三类: 停牌 ───
    {
        "id": "SUSPENSION",
        "name": "停牌",
        "category": "公司治理",
        "score": 8, "signal": "YELLOW", "priority": "P2",
        "regex": [
            r"停牌",
            r"继续停牌",
            r"筹划重大事项",
            r"筹划控制权变更",
        ],
    },
    # ─── 第四类: 业绩 ───
    {
        "id": "EARNINGS_GOOD",
        "name": "业绩利好",
        "category": "业绩报告",
        "score": 9, "signal": "GREEN", "priority": "P1",
        "regex": [
            r"(?:预计)?净利润.*增长",
            r"同比增长",
            r"(?:业绩)?预增",
            r"扭亏(?:为盈)?",
            r"首次盈利",
            r"超预期",
        ],
        "boost": [
            {"if": r"回购", "score": 10, "signal": "GREEN"},
        ]
    },
    {
        "id": "EARNINGS_BAD",
        "name": "业绩利空",
        "category": "业绩报告",
        "score": 9, "signal": "RED", "priority": "P1",
        "regex": [
            r"亏损",
            r"预亏",
            r"亏损扩大",
            r"业绩下滑",
            r"净利润.*下降",
            r"预计亏损",
            r"大幅下滑",
            r"商誉减值",
        ],
    },
    # ─── 第五类: 重大合同 ───
    {
        "id": "MAJOR_CONTRACT",
        "name": "重大合同",
        "category": "重大合同",
        "score": 8, "signal": "GREEN", "priority": "P2",
        "regex": [
            r"签订重大合同",
            r"重大合同",
            r"中标",
            r"预中标",
            r"采购协议",
            r"长期供货协议",
            r"订单",
            r"框架协议",
        ],
        "boost": [
            # 战略合作协议降级
            {"if": r"战略合作", "score": 5, "signal": "YELLOW"},
        ]
    },
    # ─── 第六类: 增持 ───
    {
        "id": "BUYBACK",
        "name": "增持",
        "category": "增减持",
        "score": 8, "signal": "GREEN", "priority": "P2",
        "regex": [
            r"增持",
            r"继续增持",
            r"增持计划",
            r"完成增持",
        ],
    },
    # ─── 第七类: 减持 ───
    {
        "id": "REDUCTION",
        "name": "减持",
        "category": "增减持",
        "score": 8, "signal": "RED", "priority": "P2",
        "regex": [
            r"减持计划",
            r"拟减持",
            r"集中竞价减持",
            r"大宗交易减持",
        ],
        "boost": [
            {"if": r"清仓减持", "score": 10, "signal": "RED"},
            {"if": r"(?:控股股东|实控人).{0,10}减持", "score": 9, "signal": "RED"},
        ]
    },
    # 减持(不含计划的单次/预披露)
    {
        "id": "REDUCTION_SIMPLE",
        "name": "减持(一般)",
        "category": "增减持",
        "score": 6, "signal": "RED", "priority": "P3",
        "regex": [r"减持"],
    },
    # ─── 第八类: 回购 ───
    {
        "id": "BUYBACK_CANCEL",
        "name": "回购注销",
        "category": "增减持",
        "score": 9, "signal": "GREEN", "priority": "P1",
        "regex": [
            r"回购注销",
            r"注销股份",
            r"股份注销",
        ],
    },
    {
        "id": "BUYBACK_NORMAL",
        "name": "股份回购",
        "category": "增减持",
        "score": 7, "signal": "GREEN", "priority": "P2",
        "regex": [
            r"股份回购",
            r"回购(?:公司|部分)?股份",
            r"回购计划",
            r"回购进展",
        ],
    },
    # ─── 第九类: 股权激励 ───
    {
        "id": "INCENTIVE",
        "name": "股权激励",
        "category": "融资股权",
        "score": 7, "signal": "GREEN", "priority": "P2",
        "regex": [
            r"股权激励",
            r"限制性股票",
            r"员工持股",
            r"股票期权",
            r"激励计划",
        ],
    },
    # ─── 第十类: 董事会变化 ───
    {
        "id": "CHAIRMAN_CHANGE",
        "name": "董事长变更",
        "category": "人事变动",
        "score": 7, "signal": "YELLOW", "priority": "P2",
        "regex": [
            r"董事长辞(?:职|任)",
            r"董事长变更",
            r"选举董事长",
        ],
    },
    {
        "id": "CEO_CHANGE",
        "name": "总经理变更",
        "category": "人事变动",
        "score": 6, "signal": "YELLOW", "priority": "P3",
        "regex": [r"总经理辞(?:职|任)", r"聘任总经理", r"聘任董事长"],
    },
    {
        "id": "CFO_CHANGE",
        "name": "财务总监变更",
        "category": "人事变动",
        "score": 5, "signal": "YELLOW", "priority": "P3",
        "regex": [r"(?:财务总监|财务负责人)辞(?:职|任)"],
    },
    # ─── 第十一类: 监管 ───
    {
        "id": "REGULATORY",
        "name": "监管处罚",
        "category": "处罚监管",
        "score": 10, "signal": "RED", "priority": "P1",
        "regex": [
            r"立案调查",
            r"证监会立案",
            r"行政处罚",
            r"涉嫌违法",
            r"涉嫌违规",
            r"收到行政处罚决定",
            r"纪律处分",
        ],
        "boost": [
            {"if": r"(?:控股股东|实控人)", "score": 10, "signal": "RED"},
        ]
    },
    # ─── 第十二类: 诉讼 ───
    {
        "id": "LITIGATION",
        "name": "诉讼仲裁",
        "category": "诉讼仲裁",
        "score": 8, "signal": "RED", "priority": "P2",
        "regex": [
            r"重大诉讼",
            r"重大仲裁",
            r"司法冻结",
            r"冻结股份",
            r"司法拍卖",
            r"执行通知",
        ],
    },
    # ─── 第十三类: ST/退市 ───
    {
        "id": "DELISTING",
        "name": "退市风险",
        "category": "处罚监管",
        "score": 10, "signal": "RED", "priority": "P1",
        "regex": [
            r"\*?ST",
            r"退市风险",
            r"终止上市",
            r"暂停上市",
        ],
    },
    # ─── 第十四类: 风险提示 ───
    {
        "id": "RISK_WARNING",
        "name": "风险提示",
        "category": "公司治理",
        "score": 4, "signal": "YELLOW", "priority": "P4",
        "regex": [
            r"风险提示",
            r"交易异常波动",
            r"严重异常波动",
            r"核查公告",
            r"媒体报道说明",
            r"澄清公告",
        ],
    },
    # ─── 第十五类: 普通公告(最低权重) ───
    {
        "id": "ROUTINE",
        "name": "普通公告",
        "category": "公司治理",
        "score": 1, "signal": "GRAY", "priority": "P4",
        "regex": [
            r"召开董事会",
            r"召开.{0,20}股东大会",
            r"监事会决议",
            r"章程修订",
            r"年度报告预约",
            r"投资者关系活动",
            r"公告编号",
            r"提示性公告",
            r"会议决议",
            r"董事会决议",
            r"股东大会决议",
            r"季度报告",
            r"季报",
            r"半年报",
            r"年度报告",
        ],
    },
]


def _match_event(title):
    """
    对标题运行事件引擎,返回 (event_id, score, signal, category, event_name)
    支持组合权重(boost):
      1. 先匹配所有事件
      2. 对匹配的事件检查 boost 条件
      3. 返回最高优先级结果
    """
    matches = []
    for ev in EVENTS:
        matched = False
        for pattern in ev["regex"]:
            if re.search(pattern, title):
                matched = True
                break
        if not matched:
            continue

        score = ev["score"]
        signal = ev["signal"]

        # 检查 boost 规则
        boost_rules = ev.get("boost", [])
        for boost in boost_rules:
            if re.search(boost["if"], title):
                score = boost.get("score", score)
                signal = boost.get("signal", signal)
                break  # 只取第一个匹配的 boost

        matches.append({
            "id": ev["id"],
            "name": ev["name"],
            "category": ev.get("category", ""),
            "score": score,
            "signal": signal,
            "priority": ev.get("priority", "P4"),
        })

    if not matches:
        return None, 0, "GRAY", "", ""

    # 按优先级 P1>P2>P3>P4 排序,同优先级按分数
    priority_order = {"P1": 0, "P2": 1, "P3": 2, "P4": 3}
    matches.sort(key=lambda m: (priority_order.get(m["priority"], 9), -m["score"]))
    best = matches[0]
    return best["id"], best["score"], best["signal"], best["category"], best["name"]


# 信号 → 中文标签
SIGNAL_LABEL = {"GREEN": "积极", "RED": "消极", "YELLOW": "中性", "GRAY": "中性"}
SIGNAL_ICON = {"GREEN": "🟢", "RED": "🔴", "YELLOW": "🟡", "GRAY": "⚪"}


def process_items(items, exchange_name):
    """事件引擎评分:对每条公告打分,丢弃 score<3(普通公告)"""
    if not items:
        return items
    result = []
    for it in items:
        title = it.get("title", "")
        eid, score, signal, category, ename = _match_event(title)
        if score < 3:
            continue  # 丢弃普通公告
        it["score"] = score
        it["hot"] = score >= 7
        it["category"] = category if category else "公司治理"
        it["sentiment"] = SIGNAL_LABEL.get(signal, "中性")
        it["event"] = ename
        it["signal"] = signal
        it["summary_zh"] = title[:30] or ename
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
