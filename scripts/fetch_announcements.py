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
