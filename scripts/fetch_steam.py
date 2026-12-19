import datetime, json, os, time, urllib.request

JP = "public/data/sales.json"
CACHE_PATH = "scripts/steam_jp_cache.json"
CAMP_ID = "steam_sale_now"

d = json.load(open(JP, encoding="utf-8"))
games = d.get("games", {})
camps = d.get("camps", {})
rows = [r for r in d.get("rows", []) if str(r[1]) != CAMP_ID]

jp_cache = {}
if os.path.exists(CACHE_PATH):
    try:
        jp_cache = json.load(open(CACHE_PATH, encoding="utf-8"))
    except Exception:
        jp_cache = {}

def has_japanese(sid):
    if sid in jp_cache:
        return bool(jp_cache[sid])
    url = f"https://store.steampowered.com/api/appdetails?appids={sid}&cc=jp&l=japanese"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
        entry = data.get(sid) or {}
        if not entry.get("success"):
            jp_cache[sid] = False
            return False
        langs = str((entry.get("data") or {}).get("supported_languages") or "")
        ok = ("日本語" in langs) or ("japanese" in langs.lower())
        jp_cache[sid] = ok
        time.sleep(0.5)
        return ok
    except Exception as e:
        print(f"  lang check failed for {sid}: {e}")
        return False

pairs = [(gid, str(g[9])) for gid, g in games.items() if len(g) > 9 and str(g[9]).isdigit()]
print(f"Checking Steam prices for {len(pairs)} games...")
today = datetime.date.today().isoformat()
on_sale = []

for i in range(0, len(pairs), 50):
    batch = pairs[i:i+50]
    ids_str = ",".join(sid for _, sid in batch)
    url = f"https://store.steampowered.com/api/appdetails?appids={ids_str}&cc=jp&filters=price_overview"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    except Exception as e:
        print(f"Price batch {i//50 + 1} error:", e)
        continue
    for gid, sid in batch:
        entry = data.get(sid) or {}
        if not entry.get("success"):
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
            on_sale.append((gid, sid, fin_p))
    time.sleep(0.4)

print(f"On sale (before JP filter): {len(on_sale)} games. Checking Japanese support...")
added = 0
skipped = 0
for idx, (gid, sid, fin_p) in enumerate(on_sale, 1):
    if has_japanese(sid):
        rows.append([int(gid), CAMP_ID, fin_p, f"https://store.steampowered.com/app/{sid}/"])
        added += 1
    else:
        skipped += 1
    if idx % 20 == 0 or idx == len(on_sale):
        print(f"  checked {idx}/{len(on_sale)} (JP ok: {added}, skipped: {skipped})")

os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
json.dump(jp_cache, open(CACHE_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

if added > 0:
    camps[CAMP_ID] = ["Steam 日本語対応セール", "Steam", today, today, 1]
else:
    camps.pop(CAMP_ID, None)

d["camps"] = camps
d["rows"] = rows
d["count"] = len(rows)
json.dump(d, open(JP, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"DONE! Steam JP-supported active sales added: {added} (skipped non-JP: {skipped})")
