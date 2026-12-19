import datetime, json, os, time, urllib.request

SALES_PATH = 'public/data/sales.json'
MASTER_PATH = 'scripts/steam_games_master.json'
CACHE_PATH = 'scripts/steam_jp_cache.json'
CAMP_ID = 'steam_sale_now'

def fetch_json(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8'))

def is_jp_supported(app_id, cache):
    key = str(app_id)
    if key in cache:
        return bool(cache[key])
    try:
        url = f'https://store.steampowered.com/api/appdetails?appids={app_id}&cc=jp&l=japanese'
        data = fetch_json(url, timeout=20)
        entry = data.get(key, {})
        if not entry.get('success'):
            return False
        langs = str(entry.get('data', {}).get('supported_languages', ''))
        ok = ('日本語' in langs) or ('japanese' in langs.lower())
        cache[key] = 1 if ok else 0
        time.sleep(0.35)
        return ok
    except Exception as e:
        print(f'lang check failed for {app_id}: {e}')
        return False

def main():
    d = json.load(open(SALES_PATH, encoding='utf-8'))
    cache = json.load(open(CACHE_PATH, encoding='utf-8')) if os.path.exists(CACHE_PATH) else {}
    master = json.load(open(MASTER_PATH, encoding='utf-8')) if os.path.exists(MASTER_PATH) else {}

    games = d.setdefault('games', {})
    # 批評空間の Steam 全作品マスターをマージ（未収録作品もチェック対象に）
    added_meta = {}
    for gid, info in master.items():
        if gid not in games:
            added_meta[gid] = info
        elif len(games[gid]) > 9 and not str(games[gid][9]).isdigit():
            games[gid][9] = info[9]

    # 全 Steam ID 収集（重複排除）
    gid_to_app = {}
    for gid, g in games.items():
        if g and len(g) > 9 and str(g[9]).isdigit():
            gid_to_app[gid] = str(g[9])
    for gid, info in added_meta.items():
        if info and len(info) > 9 and str(info[9]).isdigit():
            gid_to_app[gid] = str(info[9])

    app_ids = sorted(set(gid_to_app.values()))
    print(f'Checking Steam prices for {len(app_ids)} unique Steam apps ({len(gid_to_app)} games)...')

    prices = {}
    for i in range(0, len(app_ids), 50):
        batch = ','.join(app_ids[i:i+50])
        try:
            res = fetch_json(f'https://store.steampowered.com/api/appdetails?appids={batch}&cc=jp&filters=price_overview')
            for aid, obj in res.items():
                if not obj.get('success'):
                    continue
                pov = (obj.get('data') or {}).get('price_overview')
                if pov and int(pov.get('discount_percent', 0)) > 0:
                    final_yen = int(round(int(pov.get('final', 0)) / 100))
                    init_yen = int(round(int(pov.get('initial', 0)) / 100))
                    if final_yen > 0:
                        prices[aid] = (final_yen, init_yen)
        except Exception as e:
            print(f'price batch {i} failed: {e}')
        time.sleep(0.3)

    on_sale_gids = [(gid, aid, prices[aid]) for gid, aid in gid_to_app.items() if aid in prices]
    print(f'On sale (before JP filter): {len(on_sale_gids)} games. Checking Japanese support...')

    today = datetime.date.today().isoformat()
    new_steam_rows = []
    jp_ok = 0
    skipped = 0
    for idx, (gid, aid, (final_yen, init_yen)) in enumerate(on_sale_gids, 1):
        if is_jp_supported(aid, cache):
            # sales.json に未収録だった作品もセール中なら追加（list_price は Steam 定価を使用）
            if gid not in games and gid in added_meta:
                info = list(added_meta[gid])
                if init_yen > 0:
                    info[5] = init_yen
                games[gid] = info
            new_steam_rows.append([int(gid), CAMP_ID, final_yen, f'https://store.steampowered.com/app/{aid}/'])
            jp_ok += 1
        else:
            skipped += 1
        if idx % 30 == 0:
            print(f'  checked {idx}/{len(on_sale_gids)} (JP ok: {jp_ok}, skipped: {skipped})')

    json.dump(cache, open(CACHE_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    # 既存の steam_sale_now 行を入れ替え
    d['rows'] = [r for r in d.get('rows', []) if not (len(r) > 1 and r[1] == CAMP_ID)]
    d['rows'].extend(new_steam_rows)
    d.setdefault('camps', {})[CAMP_ID] = ['Steam 日本語対応セール', 'Steam', today, today, 1]
    d['count'] = len(d['rows'])

    json.dump(d, open(SALES_PATH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'DONE! Steam JP-supported active sales added: {jp_ok} (skipped non-JP: {skipped})')

if __name__ == '__main__':
    main()
