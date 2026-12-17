const BASES = [
  'https://erogamescape.org/~ap2/ero/toukei_kaiseki/',
  'https://erogamescape.dyndns.org/~ap2/ero/toukei_kaiseki/'
];

function corsHeaders() {
  return {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'public, max-age=1800'
  };
}

function parseTableRows(html) {
  const tableMatch = html.match(/<table[\s\S]*?<\/table>/gi) || [];
  for (const tbl of tableMatch) {
    const trs = tbl.match(/<tr[\s\S]*?<\/tr>/gi) || [];
    if (trs.length < 2) continue;
    const ths = [...trs[0].matchAll(/<th[^>]*>([\s\S]*?)<\/th>/gi)].map(m => m[1].replace(/<[^>]+>/g, '').trim());
    if (!ths.includes('game_id')) continue;
    const rows = [];
    for (const tr of trs.slice(1)) {
      const tds = [...tr.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/gi)].map(m => m[1].replace(/<[^>]+>/g, '').trim());
      if (tds.length !== ths.length) continue;
      const obj = {};
      ths.forEach((h, i) => { obj[h] = tds[i]; });
      rows.push({
        game_id: Number(obj.game_id),
        tokuten: obj.tokuten === '' ? null : Number(obj.tokuten),
        is_played: obj.is_played === 'true' || obj.is_played === 't'
      });
    }
    return rows;
  }
  return [];
}

export default {
  async fetch(request) {
    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }
    const url = new URL(request.url);
    const uid = (url.searchParams.get('uid') || '').trim();
    if (!uid) {
      return new Response(JSON.stringify({ error: 'uid parameter is required' }), { status: 400, headers: corsHeaders() });
    }
    const safeUid = uid.replace(/'/g, "''");
    const sql = `SELECT ur.game AS game_id, COALESCE(ur.tokuten::text, '') AS tokuten, CASE WHEN ur.play THEN 'true' ELSE 'false' END AS is_played FROM userreview ur WHERE ur.uid = '${safeUid}' AND (ur.play = true OR ur.tokuten IS NOT NULL);`;

    let lastStatus = 0;
    let played = [];
    for (const base of BASES) {
      try {
        const res = await fetch(base + 'sql_for_erogamer_form.php', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            'Accept-Language': 'ja,en;q=0.9',
            'Referer': base + 'sql_for_erogamer_index.php'
          },
          body: new URLSearchParams({ sql }).toString()
        });
        lastStatus = res.status;
        if (!res.ok) continue;
        const html = await res.text();
        played = parseTableRows(html);
        if (played.length > 0) break;
      } catch (e) {
        lastStatus = -1;
      }
    }

    return new Response(JSON.stringify({ uid, count: played.length, upstream_status: lastStatus, played }), {
      status: 200,
      headers: corsHeaders()
    });
  }
};
