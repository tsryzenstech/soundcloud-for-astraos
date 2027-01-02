// Runs in the page of soundcloud.com in which somebody signed in (app/phone/src/account.lyra): asks the server of that page, as the page
// itself does. `q` is what was asked. No password and no key leaves the page.
const key = decodeURIComponent((document.cookie.match('(?:^|; )oauth_token=([^;]*)') || [])[1] || ''); if (!key) throw 'signed out';
const call = async (path, how, body) => {
  const u = path.startsWith('https://') ? path : 'https://api-v2.soundcloud.com/' + path; if (!u.startsWith('https://api-v2.soundcloud.com/')) throw 'not known: ' + u;
  const r = await fetch(u, { method: how || 'GET', headers: { Authorization: 'OAuth ' + key, ...(body ? { 'Content-Type': 'application/json' } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) }), s = await r.text();
  if (r.status === 401) throw 'signed out'; if (r.status === 403 || r.status === 429) throw 'empty'; if (r.status === 404) throw 'SoundCloud does not have this any more'; if (!r.ok) throw 'SoundCloud does not answer';
  try { return JSON.parse(s); } catch { return {}; }
};
if (q.do === 'me') { const m = await call('me'); return { id: m.id, name: m.username || '', face: m.avatar_url || '', fans: m.followers_count || 0, url: m.permalink_url || '' }; }
if (q.do === 'call') return await call(q.path, q.how, q.body);
throw 'not known: ' + q.do;
