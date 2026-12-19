#!/usr/bin/env python3
import datetime, json, os, re, time, urllib.parse, urllib.request
from html.parser import HTMLParser

BASE = "https://erogamescape.org/~ap2/ero/toukei_kaiseki/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", "Referer": BASE + "sql_for_erogamer_index.php"}

class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.t = self.r = self.c = False
        self.tables, self.ct, self.cr, self.cc = [], [], [], []
    def handle_starttag(self, tag, attrs):
        if tag == "table": self.t, self.ct = True, []
        elif tag == "tr" and self.t: self.r, self.cr = True, []
        elif tag in ("td", "th") and self.r: self.c, self.cc = True, []
    def handle_data(self, d):
        if self.c: self.cc.append(d)
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.c:
            self.c = False; self.cr.append("".join(self.cc).strip())
        elif tag == "tr" and self.r:
            self.r = False
            if self.cr: self.ct.append(self.cr)
        elif tag == "table" and self.t:
            self.t = False
            if self.ct: self.tables.append(self.ct)

def run_sql(sql):
    req = urllib.request.Request(BASE + "sql_for_erogamer_form.php", data=urllib.parse.urlencode({"sql": sql}).encode(), headers=HEADERS)
    for attempt in range(5):
        try:
            html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 4:
                wait = 15 * (attempt + 1)
                print(f"429 rate-limited, waiting {wait}s and retrying...")
                time.sleep(wait)
            else:
                raise
    p = TableParser(); p.feed(html)
    tbl = next((t for t in p.tables if len(t) >= 2 and len(t[0]) >= 1), None)
    return [dict(zip(tbl[0], row)) for row in tbl[1:] if len(row) == len(tbl[0])] if tbl else []

def parse_prices(s):
    nums = [int(x) for x in re.findall(r"(\d+)\s*円", (s or "").replace(",", ""))]
    return (nums[0], nums[-1]) if len(nums) >= 2 else ((None, nums[0]) if nums else (None, None))

# 1. 全開催中セール（120日以内に終了）でデータ数30件以上の人気作を全部取得
grows = run_sql("""
SELECT DISTINCT cg.game
FROM campaignlist cl
JOIN campaign_game cg ON cl.id = cg.campaign
JOIN gamelist gl ON gl.id = cg.game
WHERE cl.end_timestamp >= CURRENT_TIMESTAMP
  AND cl.end_timestamp <= CURRENT_TIMESTAMP + INTERVAL '120 days'
  AND COALESCE(gl.count2, 0) > 50;
""")
gids = sorted({int(r["game"]) for r in grows if r.get("game", "").isdigit()})
print("Popular active games (count2>=30):", len(gids))

# 2. 各作品の開催中＋過去セール履歴を分割取得（10秒制限回避）
records = []
chunk_size = 350
for i in range(0, len(gids), chunk_size):
    chunk = ",".join(str(x) for x in gids[i:i+chunk_size])
    rows = run_sql(f"""
SELECT gl.id AS game_id, gl.gamename, bl.brandname, COALESCE(gl.median,0) AS median, COALESCE(gl.count2,0) AS count2,
  gl.sellday, COALESCE(gl.dmm,'') AS dmm, COALESCE(gl.dlsite_id,'') AS dlsite_id, COALESCE(gl.dlsite_domain,'') AS dlsite_domain, COALESCE(gl.steam::text,'') AS steam, cl.id AS campaign_id, cl.name AS campaign_name, COALESCE(sl.name,'') AS store, cg.content, COALESCE(cg.url,'') AS sale_url,
  TO_CHAR(cl.start_timestamp,'YYYY-MM-DD') AS start_date, TO_CHAR(cl.end_timestamp,'YYYY-MM-DD') AS end_date,
  CASE WHEN cl.end_timestamp >= CURRENT_TIMESTAMP THEN 'true' ELSE 'false' END AS is_active
FROM campaign_game cg JOIN campaignlist cl ON cl.id = cg.campaign JOIN gamelist gl ON gl.id = cg.game
JOIN brandlist bl ON bl.id = gl.brandname LEFT JOIN storelist sl ON cl.store = sl.id
WHERE cg.game IN ({chunk}) ORDER BY cl.start_timestamp DESC;
""")
    for r in rows:
        lp, sp = parse_prices(r.get("content", ""))
        if not r.get("game_id") or sp is None or sp <= 0: continue
        if lp is not None and lp <= 0: lp = None
        records.append({
            "game_id": int(r["game_id"]), "gamename": r["gamename"], "brandname": r["brandname"] or "不明",
            "median": int(r["median"]) if r["median"].isdigit() else None,
            "count2": int(r["count2"]) if r["count2"].isdigit() else 0,
            "sellday": r["sellday"], "list_price": lp, "campaign_id": r["campaign_id"],
            "campaign_name": r["campaign_name"], "store": r["store"] or "不明",
            "sale_price": sp, "start_date": r["start_date"], "end_date": r["end_date"],
            "is_active": r["is_active"] == "true", **({"dmm": r["dmm"].strip()} if r.get("dmm","").strip() else {}), **({"dlsite_id": r["dlsite_id"].strip(), "dlsite_domain": (r.get("dlsite_domain") or "pro").strip()} if r.get("dlsite_id","").strip() else {}), **({"steam": r["steam"].strip()} if r.get("steam","").strip().isdigit() else {}), **({"sale_url": r["sale_url"].strip()} if (r.get("sale_url") or "").startswith("http") else {})
        })
    print(f"Batch {i//chunk_size+1}/{(len(gids)+chunk_size-1)//chunk_size}: +{len(rows)} rows")
    time.sleep(4.0)

out = os.path.join("public", "data", "sales.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
by_g = {}
for r in records:
    by_g.setdefault(r["game_id"], []).append(r)
slim = []
for gid, rs in by_g.items():
    rs.sort(key=lambda x: x.get("start_date") or "")
    seen = set(); dd = []
    for r in rs:
        k = (r["game_id"], r["campaign_id"])
        if k in seen: continue
        seen.add(k); dd.append(r)
    keep = {min(dd, key=lambda x: x["sale_price"])["campaign_id"]}
    past = [r for r in dd if not r["is_active"]]
    if past: keep.add(past[-1]["campaign_id"])
    slim.extend([r for r in dd if r["is_active"] or (r.get("start_date") or "") >= "2022-01-01" or r["campaign_id"] in keep])
records = slim
# 3. シナリオライター取得 (shokushu.shubetu = 2)
writers = {}
for i in range(0, len(gids), 1500):
    chunk = ",".join(str(x) for x in gids[i:i+300])
    wrows = run_sql(f"SELECT s.game AS game_id, c.name AS writer FROM shokushu s JOIN createrlist c ON c.id = s.creater WHERE s.shubetu = 2 AND s.game IN ({chunk});")
    for wr in wrows:
        gid_s = str(wr.get("game_id", "")).strip()
        wname = (wr.get("writer") or "").strip()
        if gid_s and wname:
            lst = writers.setdefault(gid_s, [])
            if wname not in lst:
                lst.append(wname)
    time.sleep(4.0)
print(f"Writers mapped for {len(writers)} games")

# Compact v2 format (zero data loss, ~80% smaller)
games_m, camps_m, rows_m = {}, {}, []
for r in records:
    gid_s, cid_s = str(r["game_id"]), str(r["campaign_id"])
    if gid_s not in games_m:
        games_m[gid_s] = [r.get("gamename",""), r.get("brandname",""), r.get("median"), r.get("count2",0), r.get("sellday",""), r.get("list_price"), r.get("dmm",""), r.get("dlsite_id",""), r.get("dlsite_domain",""), r.get("steam","")]
    if cid_s not in camps_m:
        camps_m[cid_s] = [r.get("campaign_name",""), r.get("store",""), r.get("start_date",""), r.get("end_date",""), 1 if r.get("is_active") else 0]
    u = r.get("sale_url","")
    rows_m.append([int(gid_s), cid_s, r.get("sale_price"), u] if u else [int(gid_s), cid_s, r.get("sale_price")])
json.dump({"v": 2, "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "count": len(rows_m), "writers": writers, "games": games_m, "camps": camps_m, "rows": rows_m}, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

active_camps = len({r["campaign_id"] for r in records if r["is_active"]})
active_games = len({r["game_id"] for r in records if r["is_active"]})
print(f"SAVED: {len(records)} rows / {active_games} active games / {active_camps} active campaigns")

import subprocess
try:
    subprocess.run(["python3", "scripts/fetch_steam.py"], check=False)
except Exception as _e:
    print("steam hook skipped:", _e)


try:
    import subprocess, sys
    subprocess.run([sys.executable, 'scripts/fetch_r18_patches.py'], check=False)
except Exception as _e:
    print('r18 patch skip:', _e)
