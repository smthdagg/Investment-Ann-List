#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_announcements.py —— 公告事件引擎(Event Engine)。
四层架构: Regex Match → Event → Score → Signal
沪深(A股)与港股(HKEX)使用独立规则库,不共享正则。
"""
import json, os, sys, time, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_FILE = os.path.join(ROOT, "data_announcements.js")

# ═══════════════════════════════════════════════
# A股规则库(沪深)
# ═══════════════════════════════════════════════
CN_EVENTS = [
    {"id":"CONTROL_CHANGE","name":"控制权变更","category":"治理",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"控制权.{0,10}(?:变更|转让|变化)",r"(?:实际控制人|实控人).{0,10}(?:变更|发生变化)",
              r"协议转让.{0,10}(?:股份|股权|控制权)",r"表决权委托",r"放弃表决权",r"一致行动人",
              r"引入战略投资者",
              r"详式权益变动报告书",r"简式权益变动报告书",r"权益变动报告书",
              r"股东.{0,10}拟转让股份",r"股份转让",r"股权转让"],
     "boost":[{"if":r"停牌","score":10,"signal":"GREEN"},{"if":r"重大资产重组","score":10,"signal":"GREEN"}]},

    {"id":"REORG","name":"重大资产重组","category":"资产重组",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"借壳",r"反向收购",r"重组上市",r"重组预案",r"重大资产重组",r"发行股份购买资产",
              r"资产置换",r"吸收合并",r"换股吸收合并",r"注入资产",r"购买资产"],
     "boost":[{"if":r"停牌","score":10,"signal":"GREEN"}]},

    {"id":"SUSPENSION","name":"停牌","category":"公司治理",
     "score":8,"signal":"YELLOW","priority":"P2",
     "regex":[r"停牌",r"继续停牌",r"筹划重大事项",r"筹划控制权变更"]},

    {"id":"EARNINGS_GOOD","name":"业绩利好","category":"业绩报告",
     "score":9,"signal":"GREEN","priority":"P1",
     "regex":[r"(?:预计)?净利润.*增长",r"同比增长",r"(?:业绩)?预增",r"扭亏(?:为盈)?",r"首次盈利",r"超预期"],
     "boost":[{"if":r"回购","score":10,"signal":"GREEN"}]},

    {"id":"EARNINGS_BAD","name":"业绩利空","category":"业绩报告",
     "score":9,"signal":"RED","priority":"P1",
     "regex":[r"亏损",r"预亏",r"亏损扩大",r"业绩下滑",r"净利润.*下降",r"预计亏损",r"大幅下滑",r"商誉减值"]},

    {"id":"MAJOR_CONTRACT","name":"重大合同","category":"重大合同",
     "score":8,"signal":"GREEN","priority":"P2",
     "regex":[r"签订重大合同",r"重大合同",r"中标",r"预中标",r"采购协议",r"长期供货协议",r"订单",r"框架协议",
              r"H股发行",r"H股上市",r"分拆.*上市"],
     "boost":[{"if":r"战略合作","score":5,"signal":"YELLOW"}]},

    {"id":"BUYBACK","name":"增持","category":"增减持","score":8,"signal":"GREEN","priority":"P2",
     "regex":[r"增持",r"继续增持",r"增持计划",r"完成增持"]},

    {"id":"REDUCTION","name":"减持计划","category":"增减持","score":8,"signal":"RED","priority":"P2",
     "regex":[r"减持计划",r"拟减持",r"集中竞价减持",r"大宗交易减持"],
     "boost":[{"if":r"清仓减持","score":10,"signal":"RED"},
              {"if":r"(?:控股股东|实控人).{0,10}减持","score":9,"signal":"RED"}]},
    {"id":"REDUCTION_SIMPLE","name":"减持","category":"增减持","score":6,"signal":"RED","priority":"P3",
     "regex":[r"减持"]},

    {"id":"BUYBACK_CANCEL","name":"回购注销","category":"增减持","score":9,"signal":"GREEN","priority":"P1",
     "regex":[r"回购注销",r"注销股份",r"股份注销"]},
    {"id":"BUYBACK_NORMAL","name":"股份回购","category":"增减持","score":5,"signal":"GREEN","priority":"P3",
     "regex":[r"股份回购",r"回购(?:公司|部分)?股份",r"回购计划",r"回购进展"]},

	    {"id":"INCENTIVE","name":"股权激励","category":"融资股权","score":5,"signal":"GREEN","priority":"P3",
	     "regex":[r"股权激励",r"限制性股票",r"员工持股",r"股票期权",r"激励计划",r"考核"]},

    {"id":"CHAIRMAN_CHANGE","name":"董事长变更","category":"人事变动","score":7,"signal":"YELLOW","priority":"P2",
     "regex":[r"董事长辞(?:职|任)",r"董事长变更",r"选举董事长"]},
    {"id":"CEO_CHANGE","name":"总经理变更","category":"人事变动","score":6,"signal":"YELLOW","priority":"P3",
     "regex":[r"总经理辞(?:职|任)",r"聘任总经理",r"聘任董事长"]},
    {"id":"CFO_CHANGE","name":"财务总监变更","category":"人事变动","score":5,"signal":"YELLOW","priority":"P3",
     "regex":[r"(?:财务总监|财务负责人)辞(?:职|任)"]},

    {"id":"REGULATORY","name":"监管处罚","category":"处罚监管","score":10,"signal":"RED","priority":"P1",
     "regex":[r"立案调查",r"证监会立案",r"行政处罚",r"涉嫌违法",r"涉嫌违规",r"收到行政处罚决定",r"纪律处分"],
     "boost":[{"if":r"(?:控股股东|实控人)","score":10,"signal":"RED"}]},

    {"id":"LITIGATION","name":"诉讼仲裁","category":"诉讼仲裁","score":8,"signal":"RED","priority":"P2",
     "regex":[r"重大诉讼",r"重大仲裁",r"司法冻结",r"冻结股份",r"司法拍卖",r"执行通知"]},

    {"id":"DELISTING","name":"退市风险","category":"处罚监管","score":10,"signal":"RED","priority":"P1",
     "regex":[r"(?:被实施|实行|撤销|涉及|股票被)?\*?ST(?:风险|警示|处理)?",r"退市风险",r"终止上市",r"暂停上市",
              r"撤销.*ST",r"ST.*(?:风险|警示)",r"戴帽|摘帽",r"实施其他风险警示"]},

    {"id":"RISK_WARNING","name":"风险提示","category":"公司治理","score":4,"signal":"YELLOW","priority":"P4",
     "regex":[r"风险提示",r"交易异常波动",r"严重异常波动",r"核查公告",r"媒体报道说明",r"澄清公告"]},

    {"id":"ROUTINE","name":"普通公告","category":"公司治理","score":1,"signal":"GRAY","priority":"P4",
     "regex":[r"召开.{0,20}股东大会",r"监事会决议",r"章程修订",r"年度报告预约",r"投资者关系活动",
              r"公告编号",r"提示性公告",r"会议决议",r"董事会决议",r"股东大会决议",
              r"季度报告",r"季报",r"半年报",r"年度报告"]},
]

# ═══════════════════════════════════════════════
# 港股规则库(香港联交所 — 独立术语体系)
# ═══════════════════════════════════════════════
HK_EVENTS = [
    # ── 控制权变更 ──
    {"id":"HK_CONTROL_CHANGE","name":"控制權變更","category":"治理",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"控股股東.{0,20}(?:變更|出售股份|出售股權)",r"主要股東.{0,20}(?:出售|轉讓)",
              r"最終控股股東",r"全面要約",r"可能提出全面要約",r"股份出售",r"股權轉讓",
              r"一致行動人士",r"表決權"],
     "boost":[{"if":r"短暫停止買賣|停牌","score":10,"signal":"GREEN"}]},

    # ── 反向收购(RTO) ──
    {"id":"HK_RTO","name":"反向收購","category":"资产重组",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"反向收購",r"Reverse Takeover",r"RTO",r"非常重大收購事項",r"非常重大出售事項",
              r"上市規則第14章",r"Very Substantial Acquisition",r"Very Substantial Disposal"]},

    # ── 停牌 ──
    {"id":"HK_SUSPENSION","name":"停牌","category":"公司治理",
     "score":8,"signal":"YELLOW","priority":"P2",
     "regex":[r"短暫停止買賣",r"停牌",r"恢復買賣",r"暫停買賣"]},

    # ── 配售 ──
    {"id":"HK_PLACING","name":"配售","category":"融资股权",
     "score":8,"signal":"YELLOW","priority":"P2",
     "regex":[r"配售股份",r"先舊後新配售",r"認購股份",r"供股",r"公開發售",r"股份發行",r"配股",
              r"配售新股份",r"一般授權"]},

    # ── 业绩利好 ──
    {"id":"HK_EARNINGS_GOOD","name":"業績利好","category":"业绩报告",
     "score":9,"signal":"GREEN","priority":"P1",
     "regex":[r"盈利預喜",r"盈利增長",r"盈利警告解除",r"純利增加",r"收入增加"]},

    # ── 业绩利空 ──
    {"id":"HK_EARNINGS_BAD","name":"業績利空","category":"业绩报告",
     "score":9,"signal":"RED","priority":"P1",
     "regex":[r"盈利警告",r"預期虧損",r"虧損增加",r"純利下降",r"盈利倒退",r"業績下滑"]},

    # ── 重大合作 ──
    {"id":"HK_COOPERATION","name":"重大合作","category":"重大合同",
     "score":7,"signal":"GREEN","priority":"P2",
     "regex":[r"訂立合作協議",r"重大合同",r"戰略合作",r"中標",r"採購合同",r"框架協議",
              r"須予披露的交易",r"須予披露交易"],
     "boost":[{"if":r"(?:諒解備忘錄|MOU)","score":4,"signal":"YELLOW"}]},

    # ── 关连交易 ──
    {"id":"HK_CONNECTED","name":"關連交易","category":"公司治理",
     "score":6,"signal":"YELLOW","priority":"P3",
     "regex":[r"關連交易",r"关联交易"]},

    # ── 发行股份 ──
    {"id":"HK_SHARE_ISSUE","name":"股份發行","category":"融资股权",
     "score":6,"signal":"YELLOW","priority":"P3",
     "regex":[r"發行股份",r"股份發行"]},

    # ── 股份回购 ──
    {"id":"HK_BUYBACK","name":"股份回購","category":"增减持",
     "score":7,"signal":"GREEN","priority":"P2",
     "regex":[r"股份回購",r"購回股份",r"回購授權",r"股份註銷"],
     "boost":[{"if":r"註銷","score":9,"signal":"GREEN"}]},

    # ── 增持 ──
    {"id":"HK_INCREASE","name":"增持","category":"增减持",
     "score":8,"signal":"GREEN","priority":"P2",
     "regex":[r"增持",r"購入股份",r"增加持股",r"控股股東增持",r"董事增持"]},

    # ── 减持 ──
    {"id":"HK_REDUCTION","name":"減持","category":"增减持",
     "score":8,"signal":"RED","priority":"P2",
     "regex":[r"出售股份",r"減持",r"出售持股",r"配售現有股份"]},

    # ── 董事变化 ──
    {"id":"HK_DIRECTOR_CHANGE","name":"董事變更","category":"人事变动",
     "score":6,"signal":"YELLOW","priority":"P3",
     "regex":[r"董事辭任",r"主席辭任",r"行政總裁辭任",r"委任董事",r"委任行政總裁",r"委任主席",
              r"更換董事",r"董事變更",r"董事名單",r"獨立非執行董事"]},

    # ── 监管 ──
    {"id":"HK_REGULATORY","name":"監管處罰","category":"处罚监管",
     "score":10,"signal":"RED","priority":"P1",
     "regex":[r"聯交所譴責",r"證監會調查",r"證監會紀律處分",r"上市規則違規"],
     "boost":[{"if":r"控股股東|實控人","score":10,"signal":"RED"}]},
    {"id":"HK_INSIDE_INFO","name":"內幕消息","category":"公司治理",
     "score":8,"signal":"YELLOW","priority":"P2",
     "regex":[r"內幕消息",r"證券及期貨條例第XIVA部",r"上市規則第13\.09條"],
     "boost":[{"if":r"盈利警告|預期虧損","score":9,"signal":"RED"}]},

    # ── 诉讼 ──
    {"id":"HK_LITIGATION","name":"訴訟","category":"诉讼仲裁",
     "score":9,"signal":"RED","priority":"P2",
     "regex":[r"重大訴訟",r"仲裁",r"清盤呈請",r"清盤令",r"司法凍結",
              r"清盤",r"破產"]},

    # ── 除牌(对应A股ST) ──
    {"id":"HK_DELISTING","name":"除牌","category":"处罚监管",
     "score":10,"signal":"RED","priority":"P1",
     "regex":[r"除牌",r"取消上市地位",r"復牌指引",r"停牌.{0,10}十八個月",r"取消上市資格",
              r"停牌超過"]},

    # ── 异常波动 ──
    {"id":"HK_ABNORMAL","name":"股價異常波動","category":"公司治理",
     "score":4,"signal":"YELLOW","priority":"P4",
     "regex":[r"股價及成交量異動",r"不尋常股價波動",r"澄清公告"]},

    # ── 普通公告 ──
    {"id":"HK_ROUTINE","name":"普通公告","category":"公司治理",
     "score":1,"signal":"GRAY","priority":"P4",
     "regex":[r"股東週年大會",r"股東周年大會",r"董事會會議",r"投票結果",r"月報表",r"翌日披露報表",
              r"更改公司秘書",r"董事名單",r"董事會召開日期",r"海外監管公告",r"通函",
              r"末期業績",r"中期業績",r"年度業績"]},
]


def _match_event(title, exchange="sh"):
    """根据交易所选择规则库,运行事件匹配引擎"""
    rules = HK_EVENTS if exchange == "hk" else CN_EVENTS
    matches = []
    for ev in rules:
        matched = False
        for pattern in ev["regex"]:
            if re.search(pattern, title):
                matched = True
                break
        if not matched:
            continue
        score = ev["score"]
        signal = ev["signal"]
        for boost in ev.get("boost", []):
            if re.search(boost["if"], title):
                score = boost.get("score", score)
                signal = boost.get("signal", signal)
                break
        matches.append({"id":ev["id"],"name":ev["name"],"category":ev.get("category",""),
                        "score":score,"signal":signal,"priority":ev.get("priority","P4")})

    if not matches:
        return None, 0, "GRAY", "", ""

    priority_order = {"P1":0,"P2":1,"P3":2,"P4":3}
    matches.sort(key=lambda m: (priority_order.get(m["priority"],9), -m["score"]))
    best = matches[0]
    return best["id"], best["score"], best["signal"], best["category"], best["name"]


SIGNAL_LABEL = {"GREEN":"积极","RED":"消极","YELLOW":"中性","GRAY":"中性"}


def process_items(items, exchange_name):
    """事件引擎评分,丢弃 score<5 的普通公告"""
    if not items:
        return items
    result = []
    for it in items:
        title = it.get("title", "")
        exchange = it.get("exchange", "sh")
        eid, score, signal, category, ename = _match_event(title, exchange)
        if score < 5:
            continue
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

    for ind in data["industries"]:
        if not ind["items"]:
            continue
        n_before = len(ind["items"])
        ind["items"] = process_items(ind["items"], ind["name"])
        ind["total"] = len(ind["items"])
        hot = sum(1 for it in ind["items"] if it.get("hot"))
        print("  %s: %d → %d (%d hot)" % (ind["name"], n_before, ind["total"], hot))

    data["stats"]["sh"] = data["industries"][0]["total"]
    data["stats"]["sz"] = data["industries"][1]["total"]
    data["stats"]["hk"] = data["industries"][2]["total"]
    data["stats"]["hot"] = sum(sum(1 for it in ind["items"] if it.get("hot")) for ind in data["industries"])
    data["stats"]["total"] = sum(ind["total"] for ind in data["industries"])
    data["fetch_time"] = time.strftime("%Y-%m-%dT%H:%M:%S")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        f.write("window.ANNOUNCEMENTS = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    print("digest_announcements done: %d items, %d hot" % (data["stats"]["total"], data["stats"]["hot"]))


if __name__ == "__main__":
    main()
