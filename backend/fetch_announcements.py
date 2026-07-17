#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_announcements.py —— 沪深公告抓取(cninfo)+港股(HKEX)。零第三方依赖。"""
import json, os, sys, urllib.request, urllib.parse, re
import html as _html
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # 脚本直接在 backend/ 目录，数据文件也写在这里
DATA_FILE = os.path.join(ROOT, "data_announcements.js")

CNINFO_URL = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Referer": "http://www.cninfo.com.cn/new/commonUrl/pageOfSearch"
}

def fetch_plate(plate, max_items=500, se_date=""):
    """按交易所板块抓取公告(自动翻页直到 max_items 或翻完)"""
    items = []
    page = 1
    while len(items) < max_items:
        params = {
            "pageNum": page, "pageSize": 30, "plate": plate,
            "column": "szse", "tabName": "fulltext",
            "stock": "", "searchkey": "", "category": "", "trade": "",
            "seDate": se_date, "sortName": "", "sortType": "", "isHLtitle": "true"
        }
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(CNINFO_URL, data=data, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                result = json.loads(resp.read().decode("utf-8"))
        except:
            break
        batch = result.get("announcements", [])
        if not batch:
            break
        for ann in batch:
            ts = ann.get("announcementTime", 0)
            if ts:
                from datetime import datetime
                dt = datetime.fromtimestamp(ts / 1000)
                date_str = dt.strftime("%Y-%m-%d")
                time_str = dt.strftime("%H:%M")
                if time_str == "00:00":
                    time_str = ""
            else:
                date_str = ann.get("announcementDate", "")
                time_str = ""
            items.append({
                "code": ann.get("secCode", ""),
                "company": ann.get("secName", ""),
                "title": ann.get("announcementTitle", "").replace("<em>","").replace("</em>",""),
                "date": date_str,
                "time": time_str,
                "ts": ts,
                "pdf_url": "http://static.cninfo.com.cn/" + ann.get("adjunctUrl", "") if ann.get("adjunctUrl") else "",
                "cninfo_url": "http://www.cninfo.com.cn/new/disclosure/detail?announcementId=" + ann.get("announcementId", "") if ann.get("announcementId") else "",
                "exchange": plate
            })
        page += 1
        # 翻页时检查日期:如果最近一页全是3天前的就停
        if len(items) >= 30:
            dates = set(it["date"] for it in items[-30:])
            cutoff = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
            if all(d < cutoff for d in dates if d):
                break
    # 排序
    items.sort(key=lambda x: x.get("ts", 0), reverse=True)
    return items[:max_items]

HKEX_URL = "https://www1.hkexnews.hk/search/titlesearch.xhtml"
HKEX_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

def fetch_hkex(page_size=30):
    """从HKEX披露易抓取港股公告"""
    params = urllib.parse.urlencode({
        "lang": "zh", "category": "0", "market": "SEHK",
        "from": (datetime.now() - timedelta(days=3)).strftime("%Y%m%d"),
        "to": datetime.now().strftime("%Y%m%d")
    })
    req = urllib.request.Request(HKEX_URL + "?" + params, headers=HKEX_HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8")
    except:
        return []
    items = []
    rows = re.split(r"</tr>", html)
    count = 0
    for row in rows:
        if count >= page_size:
            break
        if '<td' not in row:
            continue
        # 提取时间
        tm = re.search(r'release-time[^>]*>.*?(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2})', row)
        if not tm:
            continue
        time_str = tm.group(1)
        try:
            dt = datetime.strptime(time_str, "%d/%m/%Y %H:%M")
        except:
            continue
        # 提取代码
        cd = re.search(r'stock-short-code[^>]*>.*?(\d{5})', row)
        code = cd.group(1) if cd else ""
        # 提取公司名
        nm = re.search(r'stock-short-name[^>]*>.*?</span>\s*([^<]+)', row)
        company = nm.group(1).strip() if nm else ""
        # 提取标题
        hl = re.search(r'class="headline"[^>]*>(.*?)<', row, re.DOTALL)
        title = _html.unescape(hl.group(1).strip()) if hl else ""
        # 提取PDF链接
        pdf = re.search(r'href="([^"]+\.pdf)"', row)
        pdf_url = "https://www1.hkexnews.hk" + pdf.group(1) if pdf else ""
        items.append({
            "code": code, "company": company, "title": title,
            "date": dt.strftime("%Y-%m-%d"), "time": dt.strftime("%H:%M"),
            "ts": int(dt.timestamp() * 1000),
            "pdf_url": pdf_url,
            "cninfo_url": pdf_url,
            "exchange": "hk"
        })
        count += 1
    print("  HKEX: %d items" % len(items), file=sys.stderr)
    return items

def main():
    # 读已有数据,计算增量日期范围(始终覆盖至少3天)
    se_date = "%s~%s" % ((datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d"), datetime.now().strftime("%Y-%m-%d"))
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            txt = f.read()
        data = json.loads(txt[txt.index("{"):txt.rindex("}")+1])
        # 增量:只拉取上次刷新之后到今天的
        last_ft = data.get("fetch_time")
        if last_ft:
            try:
                last_dt = datetime.strptime(last_ft[:10], "%Y-%m-%d")
                today = datetime.now()
                diff = (today - last_dt).days
                if 0 <= diff <= 30:
                    se_date = "%s~%s" % ((last_dt - timedelta(days=1)).strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d"))
                else:
                    se_date = "%s~%s" % ((today - timedelta(days=7)).strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d"))
            except:
                pass
    else:
        data = {"fetch_time": None, "stats": {"total":0,"hot":0,"sh":0,"sz":0,"hk":0},
                "industries":[
                    {"key":"sh","name":"上海交易所","accent":"#e74c3c","total":0,"items":[]},
                    {"key":"sz","name":"深圳交易所","accent":"#3498db","total":0,"items":[]},
                    {"key":"hk","name":"香港交易所","accent":"#f39c12","total":0,"items":[]}
                ]}

    # 抓取沪深(增量或全量)
    sh_items = fetch_plate("sh", se_date=se_date)
    sz_items = fetch_plate("sz", se_date=se_date)
    hk_items = fetch_hkex()

    # 合并去重:新数据覆盖旧数据,保留3天,每所最多100条
    def merge_items(existing, new_items, days=3, max_items=1000):
        cutoff = datetime.now() - timedelta(days=days)
        key_map = {}
        for it in new_items:
            key = it["code"] + "|" + it["date"] + "|" + it["title"]
            try:
                if datetime.strptime(it["date"], "%Y-%m-%d") >= cutoff:
                    key_map[key] = it
            except:
                key_map[key] = it
        for it in existing:
            key = it["code"] + "|" + it["date"] + "|" + it["title"]
            if key not in key_map:
                try:
                    if datetime.strptime(it["date"], "%Y-%m-%d") >= cutoff:
                        key_map[key] = it
                except:
                    pass
        result = list(key_map.values())
        result.sort(key=lambda x: x.get("date", ""), reverse=True)
        return result[:max_items]

    # 更新数据
    sh_ind = next(ind for ind in data["industries"] if ind["key"] == "sh")
    sz_ind = next(ind for ind in data["industries"] if ind["key"] == "sz")
    sh_ind["items"] = merge_items(sh_ind["items"], sh_items)
    sz_ind["items"] = merge_items(sz_ind["items"], sz_items)
    sh_ind["total"] = len(sh_ind["items"])
    sz_ind["total"] = len(sz_ind["items"])

    # 港股
    hk_ind = next(ind for ind in data["industries"] if ind["key"] == "hk")
    hk_ind["items"] = merge_items(hk_ind["items"], hk_items)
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
