// Tavino free YouTube transcript page — caption-track signer.
// POST {videoId} -> {title, tracks:[{languageCode, name, kind, baseUrl}]}
// The browser then fetches timedtext directly from YouTube (CORS-open,
// visitor's own IP). This Worker never proxies arbitrary URLs and never
// touches caption bodies.
const ALLOWED_ORIGIN = 'https://tavinosourcing.com';
const ACTOR_URL = 'https://apify.com/nathonney/youtube-transcript-scraper?utm_source=tavinosourcing&utm_medium=free-tool&utm_campaign=transcript';

const CLIENTS = [
  {
    name: 'IOS',
    ua: 'com.google.ios.youtube/20.10.38 (iPhone16,2; U; CPU iOS 18_3_2 like Mac OS X;)',
    context: { client: { clientName: 'IOS', clientVersion: '20.10.38', deviceMake: 'Apple', deviceModel: 'iPhone16,2', osName: 'iPhone', osVersion: '18.3.2.22D82', hl: 'en', gl: 'US' } },
  },
  {
    name: 'ANDROID',
    ua: 'com.google.android.youtube/19.29.37 (Linux; U; Android 14) gzip',
    context: { client: { clientName: 'ANDROID', clientVersion: '19.29.37', androidSdkVersion: 34, osName: 'Android', osVersion: '14', hl: 'en', gl: 'US' } },
  },
  {
    name: 'MWEB',
    ua: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
    context: { client: { clientName: 'MWEB', clientVersion: '2.20240726.01.00', hl: 'en', gl: 'US' } },
  },
];

function corsHeaders(origin) {
  return {
    'Access-Control-Allow-Origin': origin,
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Vary': 'Origin',
  };
}

function json(body, status, origin) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', ...corsHeaders(origin) },
  });
}

// Per-IP counters in the Cache API (best-effort; per-colo).
async function rateLimited(ip) {
  const cache = caches.default;
  const now = new Date();
  const minuteKey = `https://ratelimit.invalid/m/${ip}/${now.toISOString().slice(0, 16)}`;
  const dayKey = `https://ratelimit.invalid/d/${ip}/${now.toISOString().slice(0, 10)}`;
  async function bump(key, ttl) {
    const hit = await cache.match(key);
    const n = hit ? parseInt(await hit.text(), 10) + 1 : 1;
    await cache.put(key, new Response(String(n), { headers: { 'Cache-Control': `max-age=${ttl}` } }));
    return n;
  }
  const perMinute = await bump(minuteKey, 120);
  if (perMinute > 10) return true;
  const perDay = await bump(dayKey, 90000);
  return perDay > 100;
}

async function fetchTracks(videoId) {
  let lastReason = 'unknown';
  for (const client of CLIENTS) {
    for (let attempt = 0; attempt < (client.name==='IOS'?8:2); attempt++) {
      try {
        const ctx = JSON.parse(JSON.stringify(client.context));
        if (client.name === 'IOS') {
          const models = ['iPhone16,2','iPhone15,3','iPhone14,5','iPhone13,2'];
          ctx.client.deviceModel = models[attempt % models.length];
        }
        const res = await fetch('https://www.youtube.com/youtubei/v1/player?prettyPrint=false', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'User-Agent': client.ua },
          body: JSON.stringify({ context: ctx, videoId }),
        });
        if (!res.ok) { lastReason = `player_http_${res.status}`; continue; }
        const data = await res.json();
        const status = data?.playabilityStatus?.status;
        if (status && status !== 'OK') {
          lastReason = status;
          // Hard failures: retrying other clients won't help.
          if (status === 'ERROR' || status === 'UNPLAYABLE') {
            return { error: 'video_unavailable', reason: data?.playabilityStatus?.reason || status };
          }
          continue;
        }
        const tracks = data?.captions?.playerCaptionsTracklistRenderer?.captionTracks || [];
        return {
          title: data?.videoDetails?.title || '',
          author: data?.videoDetails?.author || '',
          lengthSeconds: Number(data?.videoDetails?.lengthSeconds || 0),
          tracks: tracks.map(t => ({
            languageCode: t.languageCode,
            name: t.name?.simpleText || t.name?.runs?.map(r => r.text).join('') || t.languageCode,
            kind: t.kind || '',
            baseUrl: t.baseUrl,
          })),
        };
      } catch (e) {
        lastReason = 'fetch_error';
      }
    }
  }
  return { error: 'signing_failed', reason: lastReason };
}

export default {
  async fetch(request, env, ctx) {
    const origin = request.headers.get('Origin') || '';
    if (request.method === 'OPTIONS') {
      if (origin !== ALLOWED_ORIGIN) return new Response(null, { status: 403 });
      return new Response(null, { status: 204, headers: corsHeaders(origin) });
    }
    if (origin !== ALLOWED_ORIGIN) {
      return json({ error: 'forbidden_origin' }, 403, ALLOWED_ORIGIN);
    }
    if (request.method !== 'POST') {
      return json({ error: 'method_not_allowed' }, 405, origin);
    }
    let videoId = '';
    try {
      const body = await request.json();
      videoId = String(body.videoId || '');
    } catch { /* fall through */ }
    if (!/^[A-Za-z0-9_-]{11}$/.test(videoId)) {
      return json({ error: 'invalid_video_id', message: 'That does not look like a YouTube video link or ID.' }, 400, origin);
    }
    const ip = request.headers.get('CF-Connecting-IP') || 'unknown';
    if (await rateLimited(ip)) {
      return json({
        error: 'rate_limited',
        message: 'Free tool limit reached for now. For batch transcripts, the API version does 1,000 videos for $2: ' + ACTOR_URL,
      }, 429, origin);
    }
    // Cache signed tracks 30 min (baseUrl expiry is hours).
    const cache = caches.default;
    const cacheKey = new Request(`https://cache.invalid/tracks/${videoId}`);
    const cached = await cache.match(cacheKey);
    if (cached) {
      const data = await cached.json();
      return json(data, 200, origin);
    }
    const result = await fetchTracks(videoId);
    if (result.error) {
      const status = result.error === 'video_unavailable' ? 404 : 502;
      return json({
        ...result,
        message: result.error === 'video_unavailable'
          ? 'This video is unavailable, private, or age-restricted.'
          : 'YouTube refused the free request just now. Try again in a minute — or use the API version, which runs through residential proxies: ' + ACTOR_URL,
      }, status, origin);
    }
    const payload = { videoId, ...result };
    ctx.waitUntil(cache.put(cacheKey, new Response(JSON.stringify(payload), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=1800' },
    })));
    return json(payload, 200, origin);
  },
};
