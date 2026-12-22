// Kay-t2eked men l'compte Google, w kay-sifet l'video l Buffer. BUFFER_API_KEY w ADMIN_EMAIL f Netlify env.
import cfg from '../../web/config.js';
const FS = `https://firestore.googleapis.com/v1/projects/${cfg.projectId}/databases/(default)/documents/posts`;
const SERVICES = ['instagram', 'tiktok', 'youtube'];
const out = (s, o) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json' } });

export function dueAt(hhmm, now = new Date()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Casablanca', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(now).map(x => [x.type, x.value]));
  const m = /^(\d\d):(\d\d)$/.exec(hhmm || ''); if (!m) return null;
  const local = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute), offset = local - Math.floor(now / 60000) * 60000;
  const due = Date.UTC(p.year, p.month - 1, p.day, m[1], m[2]) - offset;
  return due < +now + 300000 ? null : new Date(due).toISOString();
}
async function gql(query, variables = {}) {
  const r = await fetch('https://api.buffer.com', { method: 'POST', headers: { 'content-type': 'application/json', authorization: `Bearer ${process.env.BUFFER_API_KEY}` }, body: JSON.stringify({ query, variables }) });
  const j = await r.json().catch(() => ({}));
  if (j.errors) throw Error('Buffer: ' + j.errors.map(e => e.message).join('; ').slice(0, 300));
  if (!r.ok || !j.data) throw Error('Buffer HTTP ' + r.status);
  return j.data;
}
const meta = (s, title) => ({ instagram: { type: 'reel', shouldShareToFeed: true }, tiktok: { isBrandOrganic: true }, youtube: { title: title.replace(/[<>]/g, '').slice(0, 100), categoryId: '26', privacy: 'public', madeForKids: false } })[s];

export default async req => {
  if (req.method !== 'POST') return out(405, { error: 'POST' });
  if (!process.env.BUFFER_API_KEY || !process.env.ADMIN_EMAIL) return out(500, { error: 'Khassek tzid BUFFER_API_KEY w ADMIN_EMAIL f Netlify' });
  const token = (req.headers.get('authorization') || '').replace(/^Bearer /, '');
  const who = await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:lookup?key=${cfg.apiKey}`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ idToken: token }) }).then(r => r.json()).catch(() => ({}));
  const u = who.users?.[0];
  if (!u?.emailVerified || u.email.toLowerCase() !== process.env.ADMIN_EMAIL.trim().toLowerCase()) return out(403, { error: "Ma 3ndekch l7e9" });
  const b = await req.json().catch(() => ({})), id = String(b.id || ''), caption = String(b.caption || '').slice(0, 2200), title = String(b.title || 'Casa Shoes');
  if (!/^[\d-]{10,20}$/.test(id)) return out(400, { error: 'id ghalet' });
  const m = /github\.com[:/]([^/]+)\/([^/.]+)/.exec(process.env.REPO_URL || process.env.REPOSITORY_URL || '') ;
  const { default: repo } = await import('../../web/repo.js'), owner = repo.owner || m?.[1], name = repo.repo || m?.[2];
  const list = await fetch(`https://${owner}.github.io/${name}/index.json?${Date.now()}`).then(r => r.json()).catch(() => []);
  const v = list.find(x => x.id === id);
  if (!v) return out(404, { error: "Had l'video ma b9ach" });
  if (v.auto) return out(409, { error: "Had l'video tsift automatique" });

  // claim: ila cliquiti jouj merrat, ghir l'wla kat-douz
  const auth = { authorization: `Bearer ${token}`, 'content-type': 'application/json' }, url = `${FS}/${id}`;
  const cur = await fetch(url, { headers: auth }), old = cur.status === 404 ? null : cur.ok ? await cur.json() : undefined;
  if (old === undefined) return out(502, { error: 'Firestore ma jawebch' });
  const st = old?.fields?.status?.stringValue;
  if (old && st !== 'partial') return out(409, { error: "Had l'video déjà tsift" });
  const res = JSON.parse(old?.fields?.results?.stringValue || '{}');
  const save = (status, cond = '') => fetch(url + cond, { method: 'PATCH', headers: auth, body: JSON.stringify({ fields: { status: { stringValue: status }, results: { stringValue: JSON.stringify(res) } } }) });
  const claim = await save('posting', old ? `?currentDocument.updateTime=${encodeURIComponent(old.updateTime)}` : '?currentDocument.exists=false');
  if (!claim.ok) return out(409, { error: "Had l'video kaytsifet daba" });

  const chans = {};
  try {
    for (const o of (await gql('query{account{organizations{id}}}')).account.organizations)
      for (const c of (await gql('query($i:ChannelsInput!){channels(input:$i){id service}}', { i: { organizationId: o.id } })).channels)
        if (SERVICES.includes(c.service.toLowerCase())) chans[c.service.toLowerCase()] ??= c.id;
    if (!Object.keys(chans).length) throw Error('Ma l9it 7ta compte f Buffer');
  } catch (e) { await save('partial'); return out(502, { error: e.message }); }
  const due = b.now ? null : dueAt(b.postTime);
  await Promise.all(Object.entries(chans).filter(([s]) => !res[s]?.ok).map(async ([s, channelId]) => {
    try {
      const i = { channelId, text: caption, schedulingType: 'automatic', mode: due ? 'customScheduled' : 'shareNow', assets: [{ video: { url: v.url } }], metadata: { [s]: meta(s, title) }, ...(due && { dueAt: due }) };
      const p = (await gql('mutation($i:CreatePostInput!){createPost(input:$i){... on PostActionSuccess{post{id}} ... on MutationError{message}}}', { i })).createPost;
      if (!p?.post) throw Error(p?.message || "Buffer ma qbelch l'post"); res[s] = { ok: true };
    } catch (e) { res[s] = { ok: false, error: e.message.slice(0, 300) }; }
  }));
  const ok = Object.keys(chans).every(s => res[s]?.ok);
  await save(ok ? 'posted' : 'partial');
  return out(200, { ok, due, results: res });
};
export const config = { path: '/api/approve' };
