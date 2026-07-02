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
RULES_FILE = os.path.join(ROOT, "event_rules.json")


def _load_rules():
    """加载规则:优先从 event_rules.json, 否则用硬编码默认值"""
    if os.path.exists(RULES_FILE):
        try:
            with open(RULES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cn = data.get("cn", [])
            hk = data.get("hk", [])
            if cn and hk:
                return cn, hk
        except:
            pass
    return CN_EVENTS, HK_EVENTS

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

    # 实施完成/实施过程 最多5分
    {"id":"IMPLEMENT","name":"实施公告","category":"公司治理","score":5,"signal":"GREEN","priority":"P3",
     "regex":[r"实施完成",r"实施结果",r"实施公告",r"实施情况",r"权益分派实施"]},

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
    # ═══ 🟢 10分 极大利好 ═══
    {"id":"HK_CONTROL_CHANGE","name":"控制權變更","category":"治理",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"全面要約",r"強制性全面要約",r"自願性全面要約",r"可能提出全面要約",
              r"私有化",r"協議安排",r"反向收購",r"反收購",r"借殼上市",
              r"控制權.{0,10}(?:變更|轉讓)",r"控股股東.{0,20}(?:變更|出售股份|出售股權)",
              r"非常重大收購(?:事項)?",r"Very Substantial Acquisition"],
     "boost":[
         {"if":r"短暫停牌|停牌","score":10,"signal":"GREEN"},
         {"if":r"控股股東","score":10,"signal":"GREEN"},
         {"if":r"私有化","score":10,"signal":"GREEN"}]},

    # ═══ 🟢 9分 重大利好 ═══
    {"id":"HK_MAJOR_GOOD","name":"重大利好","category":"治理",
     "score":9,"signal":"GREEN","priority":"P1",
     "regex":[r"盈利預喜",r"盈利大幅增加",r"預期盈利增加",
              r"控股股東增持",r"主席增持",r"董事增持",
              r"股份回購",r"回購股份",r"股份註銷",
              r"特別股息",r"派發特別股息",
              r"重大合同",r"重大訂單",r"中標通知",
              r"非常重大收購",r"重大收購事項",
              r"引入戰略投資者",r"戰略投資"],
     "boost":[{"if":r"特別股息","score":10,"signal":"GREEN"},
              {"if":r"股份回購.*註銷|註銷.*股份回購","score":10,"signal":"GREEN"}]},

    # ═══ 🟢 8分 利好 ═══
    {"id":"HK_GOOD","name":"利好","category":"重大合同",
     "score":8,"signal":"GREEN","priority":"P2",
     "regex":[r"認購(?:股份|新股|事項)",r"簽訂合作協議",r"戰略合作",
              r"(?:收購|出售).*完成",r"完成(?:收購|出售)",r"恢復買賣"]},

    # ═══ 🟡 8分 警示(内幕消息/停牌) ═══
    {"id":"HK_INSIDE_INFO","name":"內幕消息","category":"公司治理",
     "score":8,"signal":"YELLOW","priority":"P2",
     "regex":[r"短暫停牌",r"停牌",r"待刊發內幕消息",
              r"內幕消息",r"待刊發公告",r"股價敏感資料",
              r"上市規則第13\.09條",r"證券及期貨條例第XIVA部"],
     "boost":[{"if":r"全面要約|私有化|控股股東","score":10,"signal":"GREEN"},
              {"if":r"盈利警告|預期虧損|核數師辭任|清盤","score":10,"signal":"RED"}]},

    # ═══ 🟡 7分 ═══
    {"id":"HK_YELLOW","name":"警示","category":"公司治理",
     "score":7,"signal":"YELLOW","priority":"P3",
     "regex":[r"延遲寄發通函",r"補充公告",r"澄清公告"]},

    # ═══ 🔴 10分 重大利空 ═══
    {"id":"HK_MAJOR_BAD","name":"重大利空","category":"处罚监管",
     "score":10,"signal":"RED","priority":"P1",
     "regex":[r"盈利警告",r"預期虧損",r"重大虧損",r"虧損擴大",
              r"清盤呈請",r"清盤",r"債務違約",r"交叉違約",
              r"無法表示意見",r"核數師辭任",
              r"除牌",r"取消上市地位",r"停牌超過.{0,5}十八個月"],
     "boost":[{"if":r"預期虧損","score":10,"signal":"RED"},
              {"if":r"延遲刊發.{0,5}(?:年度|中期)業績.{0,10}停牌","score":10,"signal":"RED"}]},

    # ═══ 🔴 9分 利空 ═══
    {"id":"HK_BAD","name":"利空","category":"增减持",
     "score":9,"signal":"RED","priority":"P2",
     "regex":[r"配售股份",r"先舊後新配售",r"供股",r"公開發售",r"折讓配售",
              r"可換股債券",r"發行可換股債券",
              r"出售股份",r"控股股東減持",r"主席減持",r"董事減持",
              r"保留意見",
              r"延遲刊發年度業績",r"延遲刊發中期業績"],
     "boost":[{"if":r"包銷","score":10,"signal":"RED"}]},

    # ═══ 🔴 8分 ═══
    {"id":"HK_BAD_MEDIUM","name":"利空(中)","category":"融资股权",
     "score":8,"signal":"RED","priority":"P3",
     "regex":[r"發行新股",r"一般授權配股",r"根據一般授權配售",r"股份配售",
              r"出售資產",r"出售附屬公司",r"主要出售事項",r"主要交易",
              r"須予披露交易",
              r"更換核數師",
              r"董事辭任",r"行政總裁辭任",r"主席辭任"]},

    # ═══ ⚪ 3分 ═══
    {"id":"HK_GRAY_MEDIUM","name":"一般公告","category":"公司治理",
     "score":3,"signal":"GRAY","priority":"P4",
     "regex":[r"更改公司名稱",r"更改股份簡稱",r"更改註冊地址"]},

    # ═══ ⚪ 2分 ═══
    {"id":"HK_GRAY_LOW","name":"例行公告","category":"公司治理",
     "score":2,"signal":"GRAY","priority":"P4",
     "regex":[r"股東特別大會",r"投票表決結果",r"翌日披露報表",r"月報表",
              r"翌日股份變動",r"委任公司秘書",r"年報",r"中期報告",r"季度報告"]},

    # ═══ ⚪ 1分 ═══
    {"id":"HK_ROUTINE","name":"普通公告","category":"公司治理",
     "score":1,"signal":"GRAY","priority":"P4",
     "regex":[r"董事會會議通知",r"董事名單(?:更新)?",r"股東周年大會",
              r"末期業績",r"中期業績",r"年度業績",
              r"環境、社會及管治報告",r"企業管治報告",
              r"海外監管公告",r"通函",
              r"委任代表表格",r"股份計劃"]},
]


def _match_event(title, exchange="sh"):
    """根据交易所选择规则库,运行事件匹配引擎"""
    rules = _load_rules()
    rule_set = rules[1] if exchange == "hk" else rules[0]
    matches = []
    for i, ev in enumerate(rule_set):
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
                        "score":score,"signal":signal,"priority":ev.get("priority","P4"),"idx":i})

    if not matches:
        return None, 0, "GRAY", "", ""

    priority_order = {"P1":0,"P2":1,"P3":2,"P4":3}
    matches.sort(key=lambda m: (m.get("idx", 999), -m["score"]))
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
