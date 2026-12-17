export default {
  async fetch(request) {
    const url = new URL(request.url);
    const uid = (url.searchParams.get('uid') || 'Knnk').trim();
    const target = `https://erogamescape.org/~ap2/ero/toukei_kaiseki/user_infomation.php?user=${encodeURIComponent(uid)}`;
    const res = await fetch(target, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Accept-Language': 'ja,en;q=0.9'
      }
    });
    const text = await res.text();
    return new Response(JSON.stringify({ status: res.status, len: text.length, preview: text.slice(0, 200) }), {
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Access-Control-Allow-Origin': '*' }
    });
  }
};
