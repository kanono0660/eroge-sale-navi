import datetime, json, time, urllib.request

JP = "public/data/sales.json"
CAMP_ID = "steam_sale_now"

d = json.load(open(JP, encoding="utf-8"))
games = d.get("games", {})
camps = d.get("camps", {})
rows = d.get("rows", [])

# 前回の steam_sale_now 行を削除（重複防止）
rows = [r for r in rows if str(r[1]) != CAMP_ID]

pairs = []
for gid, g in games.items():
    if len(g) > 9 and str(g[9]).isdigit():
        pairs.append((gid, str(g[9])))

print(f"Checking Steam prices for {len(pairs)} games...")
today = datetime.date.today().isoformat()
added = 0

for i in range(0, len(pairs), 50):
    batch = pairs[i:i+50]
    ids_str = ",".join(sid for _, sid in batch)
    url = f"https://store.steampowered.com/api/appdetails?appids={ids_str}&cc=jp&filters=price_overview"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    except Exception as e:
        print(f"Batch {i//50 + 1} error:", e)
        continue

    for gid, sid in batch:
        entry = data.get(sid)
        if not entry or not entry.get("success"):
            continue
        po = (entry.get("data") or {}).get("price_overview")
        if not po:
            continue
        init_p = int(po.get("initial") or 0) // 100
        fin_p = int(po.get("final") or 0) // 100
        disc = int(po.get("discount_percent") or 0)
        if init_p > 0 and not games[gid][5]:
            games[gid][5] = init_p
        if disc > 0 and fin_p > 0:
            rows.append([int(gid), CAMP_ID, fin_p, f"https://store.steampowered.com/app/{sid}/"])
            added += 1
    print(f"  Batch {i//50 + 1}/{(len(pairs)+49)//50}: total on sale = {added}")
    time.sleep(0.5)

if added > 0:
    camps[CAMP_ID] = ["Steam 開催中セール", "Steam", today, today, 1]
else:
    camps.pop(CAMP_ID, None)

d["camps"] = camps
d["rows"] = rows
d["count"] = len(rows)
json.dump(d, open(JP, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"DONE! Steam active sales added: {added}")
