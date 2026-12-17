export default {
  async fetch(request) {
    const url = new URL(request.url);
    const uid = (url.searchParams.get('uid') || 'Knnk').trim().replace(/'/g, "''");
    const sql = `SELECT ur.game AS game_id, COALESCE(ur.tokuten::text,'') AS tokuten FROM userreview ur WHERE ur.uid='${uid}' AND (ur.play=true OR ur.tokuten IS NOT NULL);`;
    const base = 'https://erogamescape.dyndns.org/~ap2/ero/toukei_kaiseki/';
    const res = await fetch(base + 'sql_for_erogamer_form.php', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Referer': base + 'sql_for_erogamer_index.php'
      },
      body: new URLSearchParams({ sql }).toString()
    });
    const text = await res.text();
    return new Response(JSON.stringify({ status: res.status, has_table: text.includes('<table'), len: text.length, preview: text.slice(0, 160) }), {
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Access-Control-Allow-Origin': '*' }
    });
  }
};
