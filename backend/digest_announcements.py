#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""digest_announcements.py —— 公告事件引擎(Event Engine)。
四层架构: Regex Match → Event → Score → Signal
沪深(A股)与港股(HKEX)使用独立规则库,不共享正则。
"""
import json, os, sys, time, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # 脚本直接在 backend/ 目录，数据和规则文件也在这里
DATA_FILE = os.path.join(ROOT, "data_announcements.js")
RULES_FILE = os.path.join(ROOT, "event_rules.json")


def _load_rules():
    """加载规则:优先从 event_rules.json, 否则用硬编码默认值
    返回 (cn_rules, hk_rules, exclude_patterns)
    """
    if os.path.exists(RULES_FILE):
        try:
            with open(RULES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cn = data.get("cn", [])
            hk = data.get("hk", [])
            exclude = data.get("exclude", [])
            if cn and hk:
                return cn, hk, exclude
        except:
            pass
    return CN_EVENTS, HK_EVENTS, []


def _compile_exclude(patterns):
    """把 exclude 规则字符串编译成正则列表"""
    return [re.compile(p) for p in patterns] if patterns else []

# ═══════════════════════════════════════════════
# A股规则库(沪深)
# ═══════════════════════════════════════════════
CN_EVENTS = [
    {"id":"CONTROL_CHANGE","name":"控制权变更","category":"治理",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"控制权.{0,10}(?:变更|转让|变化)",r"(?:实际控制人|实控人).{0,10}(?:变更|发生变化)",
              r"协议转让.{0,10}(?:股份|股权|控制权)",r"表决权委托",r"放弃表决权",
              r"引入战略投资者",
              r"股东.{0,10}拟转让股份",
              r"权益变动报告书",r"简式权益变动",r"详式权益变动"],
     "boost":[{"if":r"停牌","score":10,"signal":"GREEN"},{"if":r"重大资产重组","score":10,"signal":"GREEN"}],
     "demote":[{"if":r"进展公告|实施进展","cap":5,"signal":"YELLOW"},
               {"if":r"权益变动报告书|简式权益变动|详式权益变动","cap":5,"signal":"YELLOW"},
               {"if":r"提示性公告","cap":6,"signal":"YELLOW"}]},

    {"id":"REORG","name":"重大资产重组","category":"资产重组",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"借壳",r"反向收购",r"重组上市",r"重组预案",r"重大资产重组",
              r"资产置换",r"吸收合并",r"换股吸收合并",r"注入资产"],
     "boost":[{"if":r"停牌","score":10,"signal":"GREEN"}],
     "demote":[{"if":r"进展公告|实施进展","cap":5,"signal":"YELLOW"},
               {"if":r"问询函回复|修订|修订稿|修订说明|更新","cap":5,"signal":"YELLOW"},
               {"if":r"财务顾问报告|法律意见|会计师|评估|律师事务所|证券股份有限公司","cap":5,"signal":"YELLOW"},
               {"if":r"报告书摘要|配套资金","cap":5,"signal":"YELLOW"}]},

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
     "boost":[{"if":r"战略合作","score":5,"signal":"YELLOW"}],
     "demote":[{"if":r"进展公告|实施进展","cap":5,"signal":"YELLOW"}]},

    # 实施完成/实施过程 最多5分
    {"id":"IMPLEMENT","name":"实施公告","category":"公司治理","score":5,"signal":"GREEN","priority":"P3",
     "regex":[r"实施完成",r"实施结果",r"实施公告",r"实施情况",r"权益分派实施"]},

    {"id":"BUYBACK","name":"增持","category":"增减持","score":8,"signal":"GREEN","priority":"P2",
     "regex":[r"增持",r"继续增持",r"增持计划",r"完成增持"],
     "demote":[{"if":r"进展公告|实施进展","cap":5,"signal":"YELLOW"}]},

    {"id":"REDUCTION","name":"减持计划","category":"增减持","score":8,"signal":"RED","priority":"P2",
     "regex":[r"减持计划",r"拟减持",r"集中竞价减持",r"大宗交易减持"],
     "boost":[{"if":r"清仓减持","score":10,"signal":"RED"},
              {"if":r"(?:控股股东|实控人).{0,10}减持","score":9,"signal":"RED"}],
     "demote":[{"if":r"进展公告|实施进展","cap":5,"signal":"YELLOW"}]},
    {"id":"REDUCTION_SIMPLE","name":"减持","category":"增减持","score":6,"signal":"RED","priority":"P3",
     "regex":[r"减持"]},

    {"id":"BUYBACK_CANCEL","name":"回购注销","category":"增减持","score":9,"signal":"GREEN","priority":"P1",
     "regex":[r"回购注销"],
     "demote":[{"if":r"进展公告|实施进展","cap":5,"signal":"YELLOW"}]},
    {"id":"BUYBACK_NORMAL","name":"股份回购","category":"增减持","score":5,"signal":"GREEN","priority":"P3",
     "regex":[r"股份回购",r"回购(?:公司|部分)?股份",r"回购计划",r"回购进展",r"股份注销",r"注销股份"]},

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
     "regex":[r"重大诉讼",r"重大仲裁",r"司法冻结",r"冻结股份",r"司法拍卖",r"执行通知"],
     "demote":[{"if":r"解除|解冻|撤销","cap":6,"signal":"GREEN"}]},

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
# 港股规则库(香港联交所 — 按重组/卖盘信号体系打分)
# 权重:10=极强信号 8-9=高价值重组/卖盘 5-7=辅助确认 1-4=弱信号
# ═══════════════════════════════════════════════
HK_EVENTS = [
    # ═══ 🟢 10分 控制权变化/要约收购(最高优先级) ═══
    {"id":"HK_OFFER","name":"要約收購","category":"治理",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"可能要約",r"要約期",r"收購守則",r"規則3\.7",r"規則3\.5",
              r"強制性全面要約",r"無條件強制性現金要約",r"自願有條件現金要約",
              r"要約成為無條件",r"綜合文件",
              r"全面要約",r"可能提出全面要約"],
     "demote":[{"if":r"要約失效|不進行要約","cap":5,"signal":"YELLOW"},
               {"if":r"進展公告|進展情況","cap":6,"signal":"YELLOW"}]},

    {"id":"HK_CONTROL_CHANGE","name":"控制權變更","category":"治理",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"控股股東出售股份",r"主要股東出售股份",r"股份買賣協議",
              r"完成股份轉讓",r"完成買賣協議",r"新控股股東",
              r"控制權變更",r"最終實益擁有人變更",r"轉讓股份",r"股權轉讓",
              r"私有化",r"協議安排",
              r"控制權.{0,10}(?:變更|轉讓)",r"控股股東.{0,20}(?:變更|出售)"],
     "boost":[{"if":r"短暫停牌|停牌","score":10,"signal":"GREEN"}],
     "demote":[{"if":r"進展公告|進展情況","cap":6,"signal":"YELLOW"}]},

    # ═══ 🟢 10分 重大资产重组 ═══
    {"id":"HK_REORG","name":"資產重組","category":"资产重组",
     "score":10,"signal":"GREEN","priority":"P1",
     "regex":[r"反向收購",r"反收購",r"借殼上市",r"極端交易",
              r"非常重大收購",r"非常重大出售",r"重大收購事項",r"重大出售事項",
              r"白洗豁免",r"清洗豁免",
              r"資產注入",r"債務資本化",r"債轉股"],
     "demote":[{"if":r"進展公告|進展情況","cap":5,"signal":"YELLOW"}]},

    # ═══ 🟢 9分 重大利好 ═══
    {"id":"HK_MAJOR_GOOD","name":"重大利好","category":"治理",
     "score":9,"signal":"GREEN","priority":"P1",
     "regex":[r"盈利預喜",r"盈利大幅增加",r"預期盈利增加",
              r"控股股東增持",r"主席增持",r"董事增持",
              r"特別股息",r"派發特別股息",
              r"一致行動人士",r"戰略投資者",r"引入戰略投資者",
              r"達成復牌指引",r"撤回清盤呈請",r"駁回清盤呈請",
              r"債務重組",r"重組支持協議",r"補發業績",
              r"委任主席",r"董事會重組"],
     "boost":[{"if":r"特別股息","score":10,"signal":"GREEN"}],
     "demote":[{"if":r"進展公告|進展情況","cap":6,"signal":"YELLOW"}]},

    # ═══ 🟢 8分 利好/复牌 ═══
    {"id":"HK_GOOD","name":"利好","category":"重大合同",
     "score":8,"signal":"GREEN","priority":"P2",
     "regex":[r"股份回購",r"回購股份",r"股份註銷",
              r"復牌",r"恢復買賣",r"復牌指引",
              r"認購事項",r"認購協議",r"發行認購股份",r"關連認購",r"股份認購完成",
              r"特別授權",r"代價股份",
              r"收購目標公司",r"出售附屬公司",r"主要交易",
              r"資本重組",r"股本重組",r"削減股本",
              r"主席辭任",r"委任新主席",
              r"補發年報",r"債務重組"],
     "demote":[{"if":r"進展公告|進展情況","cap":6,"signal":"YELLOW"}]},

    # ═══ 🟡 9分 待刊发内幕消息(极重要,可能接重大交易/要约) ═══
    {"id":"HK_PENDING_INSIDE","name":"待刊發內幕消息","category":"公司治理",
     "score":9,"signal":"YELLOW","priority":"P1",
     "regex":[r"待刊發內幕消息"]},

    # ═══ 🟡 8分 内幕消息/短暂停牌 ═══
    {"id":"HK_INSIDE_INFO","name":"內幕消息","category":"公司治理",
     "score":8,"signal":"YELLOW","priority":"P2",
     "regex":[r"短暫停牌",r"內幕消息",r"股價敏感資料",
              r"上市規則第13\.09條",r"證券及期貨條例第XIVA部"],
     "boost":[{"if":r"全面要約|私有化|控股股東|可能要約","score":10,"signal":"GREEN"},
              {"if":r"盈利警告|預期虧損|清盤","score":10,"signal":"RED"}]},

    # ═══ 🔴 10分 重大利空/除牌 ═══
    {"id":"HK_MAJOR_BAD","name":"重大利空","category":"处罚监管",
     "score":10,"signal":"RED","priority":"P1",
     "regex":[r"除牌",r"取消上市地位",r"清盤令",r"委任清盤人",
              r"不發表意見",r"法證調查"]},

    # ═══ 🔴 9分 利空 ═══
    {"id":"HK_BAD","name":"利空","category":"处罚监管",
     "score":9,"signal":"RED","priority":"P2",
     "regex":[r"盈利警告",r"預期虧損",r"重大虧損",r"虧損擴大",
              r"清盤呈請",r"債務違約",r"交叉違約",r"貸款違約",
              r"保留意見",r"無法表示意見",
              r"核數師辭任",r"更換核數師",
              r"獨立調查",r"未能刊發財報"]},

    # ═══ 🟡 7分 停牌/警示 ═══
    {"id":"HK_SUSPEND","name":"停牌","category":"公司治理",
     "score":7,"signal":"YELLOW","priority":"P3",
     "regex":[r"停牌",r"繼續停牌",r"額外復牌指引"]},
    {"id":"HK_YELLOW","name":"警示","category":"公司治理",
     "score":7,"signal":"YELLOW","priority":"P3",
     "regex":[r"延遲寄發通函",r"補充公告",r"澄清公告",r"復牌進展"]},

    # ═══ 🟡 7分 董监高异动(匹配港交所类别标签) ═══
    {"id":"HK_DIRECTOR_CHANGE","name":"董監高異動","category":"人事变动",
     "score":7,"signal":"YELLOW","priority":"P2",
     "regex":[r"更換董事或重要行政職能或職責的變更",r"更換行政總裁",
              r"更換審核委員會成員",r"更換薪酬委員會成員",r"更換提名委員會成員",
              r"重選或委任董事",r"委任董事",r"委任執行董事",
              r"董事名單和他們的地位和作用",r"董事會組成變更",
              r"行政總裁辭任",r"執行董事辭任"],
     "boost":[{"if":r"主席辭任|罷免|免任","score":8,"signal":"RED"}],
     "demote":[{"if":r"進展公告|進展情況","cap":6,"signal":"YELLOW"}]},

    # ═══ 🟡 7分 股权异动(匹配港交所类别标签) ═══
    {"id":"HK_SHAREHOLDER_CHANGE","name":"股權異動","category":"增减持",
     "score":7,"signal":"YELLOW","priority":"P2",
     "regex":[r"股權出現變動",r"公眾持股量充足度",
              r"股權架構變動",r"股份合併",r"削減股本"],
     "boost":[{"if":r"控股股東.*減持|控股股東.*出售|大股東.*減持","score":9,"signal":"RED"},
              {"if":r"控股股東.*增持","score":9,"signal":"GREEN"}],
     "demote":[{"if":r"進展公告|進展情況","cap":6,"signal":"YELLOW"}]},

    # ═══ 🟡 6分 融资/配售(普通,需看对象和规模) ═══
    {"id":"HK_FINANCING","name":"融資配售","category":"融资股权",
     "score":6,"signal":"YELLOW","priority":"P3",
     "regex":[r"配售",r"配售新股",r"供股",r"公開發售",
              r"根據一般授權配售",r"根據一般性授權發行股份",
              r"發行可轉換證券",r"可換股債券",r"發行可換股債券",
              r"一般授權",r"根據特別授權配售",
              r"須予披露交易",r"須予披露的交易",
              r"終止業務",r"暫停經營",r"業務轉型",r"戰略轉型"]},
     # boost 提到8分:特别授权配售(可能引战)、承兑票据
    # (在 _match_event 里用 boost 处理,这里不重复)

    # ═══ 🟡 6分 延迟发表业绩(年度6分,中期5分) ═══
    {"id":"HK_DELAY_RESULTS","name":"延遲業績","category":"公司治理",
     "score":6,"signal":"YELLOW","priority":"P3",
     "regex":[r"延遲刊發年度業績",r"延遲發表業績",r"延遲刊發.{0,5}業績",
              r"延遲寄發年報",r"內部監控審查",r"調查結果"],
     "demote":[{"if":r"中期業績","cap":5,"signal":"YELLOW"}]},

    # ═══ ⚪ 5分 弱信号 ═══
    {"id":"HK_WEAK","name":"一般事項","category":"公司治理",
     "score":5,"signal":"GRAY","priority":"P4",
     "regex":[r"延遲刊發中期業績",r"新業務",r"多元化發展",
              r"非執行董事辭任",r"獨立非執行董事辭任",
              r"更換公司秘書",r"更換授權代表",r"更換合規顧問",
              r"委任新核數師",r"關連交易",r"持續關連交易"]},

    # ═══ ⚪ 3分 ═══
    {"id":"HK_GRAY_MEDIUM","name":"一般公告","category":"公司治理",
     "score":3,"signal":"GRAY","priority":"P4",
     "regex":[r"更改公司名稱",r"更改股份簡稱",r"更改註冊地址",r"股份拆細"]},

    # ═══ ⚪ 2分 ═══
    {"id":"HK_GRAY_LOW","name":"例行公告","category":"公司治理",
     "score":2,"signal":"GRAY","priority":"P4",
     "regex":[r"股東特別大會",r"投票表決結果",r"翌日披露報表",r"月報表",
              r"翌日股份變動",r"年報",r"中期報告",r"季度報告",
              r"暫停辦理過戶登記手續",r"股息或分派"]},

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
        # demote:例行/进展类关键词降低评分
        for demote in ev.get("demote", []):
            if re.search(demote["if"], title):
                cap = demote.get("cap", 5)
                if score > cap:
                    score = cap
                signal = demote.get("signal", signal)
                break
        matches.append({"id":ev["id"],"name":ev["name"],"category":ev.get("category",""),
                        "score":score,"signal":signal,"priority":ev.get("priority","P4"),"idx":i})

    if not matches:
        return None, 0, "GRAY", "", ""

    priority_order = {"P1":0,"P2":1,"P3":2,"P4":3}
    matches.sort(key=lambda m: (m.get("idx", 999), -m["score"]))
    best = matches[0]

    # 优先级覆盖:股票交易异常波动/核查公告是交易所例行风险提示,
    # 即使标题带 *ST 前缀也不是退市风险事件,应按风险提示(4分)处理而非退市风险(10分)
    if re.search(r"交易异常波动|严重异常波动|核查公告", title):
        for m in matches:
            if m["id"] in ("RISK_WARNING", "RULE_cn_19") or "异常波动" in str(m.get("name","")):
                best = m; break

    # 港交所优先级覆盖:含"股權出現變動"的标题实质是股权异动,
    # 不应被靠前的"內幕消息"规则抢走
    if exchange == "hk" and re.search(r"股權出現變動", title):
        for m in matches:
            if m["id"] == "HK_SHAREHOLDER_CHANGE":
                best = m; break

    # 港交所优先级覆盖:含"更換董事/更換行政總裁"的归董监高异动,不被"復牌"抢走
    if exchange == "hk" and re.search(r"更換董事|更換行政總裁|更換.{0,6}委員會成員", title):
        for m in matches:
            if m["id"] == "HK_DIRECTOR_CHANGE":
                best = m; break

    # 港交所优先级覆盖:含"延遲發表業績/延遲刊發業績"的归延迟业绩,不被"停牌"抢走
    if exchange == "hk" and re.search(r"延遲發表業績|延遲刊發.{0,5}業績", title):
        for m in matches:
            if m["id"] == "HK_DELAY_RESULTS":
                best = m; break

    bid, score, signal, category, ename = best["id"], best["score"], best["signal"], best["category"], best["name"]

    # 全局 demote:进展类公告是已披露事件的后续更新,信息量低,统一封顶 6 分
    # (6 分保留显示但不进热点;score<6 的常规公告才被丢弃)
    if re.search(r"进展(?:公告|情况|暨|的|事项)?|实施进展|进展暨", title):
        if score > 6:
            score = 6
            signal = "YELLOW"
    return bid, score, signal, category, ename


SIGNAL_LABEL = {"GREEN":"积极","RED":"消极","YELLOW":"中性","GRAY":"中性"}


# ═══════════════════════════════════════════════
# 排除规则:命中即丢弃,不评分不显示
# (终止减持计划 = 不再减持,无信号价值,直接忽略)
# main() 启动时从 event_rules.json 的 "exclude" 段覆盖此默认值
# ═══════════════════════════════════════════════
EXCLUDE_PATTERNS = [
    re.compile(r"提前终止.{0,10}减持"),   # 提前终止减持计划 / 提前终止股份减持计划
    re.compile(r"终止.{0,10}减持计划"),   # 终止减持计划
]


def _is_excluded(title):
    """命中排除规则返回 True,该公告直接丢弃"""
    for p in EXCLUDE_PATTERNS:
        if p.search(title):
            return True
    return False

def process_items(items, exchange_name):
    """事件引擎评分,丢弃 score<5的普通公告;同一公司仅保留最高分公告"""
    if not items:
        return items
    scored = []
    for it in items:
        title = it.get("title", "")
        exchange = it.get("exchange", "sh")
        if _is_excluded(title):
            continue   # 命中排除规则:直接丢弃(如"提前终止减持计划")
        eid, score, signal, category, ename = _match_event(title, exchange)
        if score < 6:
            continue   # 丢弃 P3/P4 常规公告(股权激励实施、股份回购、普通公告等),只保留 score≥6
        it["score"] = score
        it["hot"] = score >= 7
        it["category"] = category if category else "公司治理"
        it["sentiment"] = SIGNAL_LABEL.get(signal, "中性")
        it["event"] = ename
        it["signal"] = signal
        it["summary_zh"] = title or ename  # 公告无简介,用完整标题(不截断)
        scored.append(it)

    # 同公司去重:同一股票代码仅保留得分最高的一条(消除权益变动报告书/重组配套文件等重复杂音)
    by_code = {}
    for it in scored:
        code = it.get("code", "")
        if not code:
            by_code[id(it)] = it
            continue
        if code not in by_code or it["score"] > by_code[code]["score"]:
            # 若已存在同代码公告,且新公告分数更高,替换;否则保留原公告
            by_code[code] = it
    return list(by_code.values())


def main():
    global EXCLUDE_PATTERNS
    # 从 event_rules.json 加载 exclude 规则覆盖默认值
    _, _, exclude_strs = _load_rules()
    if exclude_strs:
        EXCLUDE_PATTERNS = _compile_exclude(exclude_strs)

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
