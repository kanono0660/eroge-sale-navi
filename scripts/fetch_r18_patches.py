import json, os, time, urllib.request

SALES_PATH = 'public/data/sales.json'
CACHE_PATH = 'scripts/steam_r18_cache.json'

def vndb_post(path, body):
    req = urllib.request.Request(
        f'https://api.vndb.org/kana/{path}',
        data=json.dumps(body).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'User-Agent': 'eroge-sale-navi/1.0'}
    )
    return json.loads(urllib.request.urlopen(req, timeout=15).read().decode('utf-8'))

def main():
    d = json.load(open(SALES_PATH, encoding='utf-8'))
    cache = json.load(open(CACHE_PATH, encoding='utf-8')) if os.path.exists(CACHE_PATH) else {}

    # Steamセール中の作品を対象（キャッシュ済みのものは再問い合わせしない）
    active_gids = {str(r[0]) for r in d.get('rows', []) if len(r) > 1 and r[1] == 'steam_sale_now'}
    targets = []
    for gid in sorted(active_gids, key=lambda x: int(x)):
        g = d.get('games', {}).get(gid)
        if g and len(g) > 9 and str(g[9]).isdigit():
            targets.append((gid, g[0], int(g[9])))

    print(f'Checking JP R18 patch info for {len(targets)} active Steam games...')
    updated = 0
    for i, (gid, name, app_id) in enumerate(targets, 1):
        key = str(app_id)
        if key in cache:
            continue
        try:
            r1 = vndb_post('release', {'filters': ['extlink', '=', ['steam', app_id]], 'fields': 'id,vns.id'})
            if not r1.get('results'):
                cache[key] = 0
            else:
                vn_id = r1['results'][0]['vns'][0]['id']
                r2 = vndb_post('release', {
                    'filters': ['and', ['vn', '=', ['id', '=', vn_id]], ['patch', '=', 1], ['minage', '>=', 18], ['lang', '=', 'ja']],
                    'fields': 'id'
                })
                cache[key] = 1 if r2.get('results') else 0
            updated += 1
        except Exception as e:
            print(f'  skip {app_id} ({name}): {e}')
        if i % 20 == 0:
            print(f'  progress {i}/{len(targets)} (newly checked: {updated})')
        time.sleep(0.3)

    json.dump(cache, open(CACHE_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    r18_map = {}
    for gid, g in d.get('games', {}).items():
        if g and len(g) > 9 and str(g[9]).isdigit():
            if cache.get(str(g[9])) == 1:
                r18_map[gid] = 1
    d['r18_patches'] = r18_map
    json.dump(d, open(SALES_PATH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'DONE! Saved {len(r18_map)} JP R18-patch games into sales.json (newly checked: {updated})')

if __name__ == '__main__':
    main()
