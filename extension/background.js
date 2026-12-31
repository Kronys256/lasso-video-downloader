// Liaison avec Lasso, qui écoute sur 127.0.0.1 (ytdlgui/bridge.py). Tout passe par ici et non
// par la fenêtre de l'extension : elle se ferme dès qu'on clique ailleurs, par exemple sur la
// demande d'accès au site ou dans Lasso.
const PORTS = [47653, 47654, 47655];   // les mêmes que dans ytdlgui/bridge.py

const hex = n => [...crypto.getRandomValues(new Uint8Array(n))].map(b => b.toString(16).padStart(2, '0')).join('');

async function post(port, path, data, headers = {}, timeout = 3000) {
  const r = await fetch(`http://127.0.0.1:${port}${path}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', ...headers }, credentials: 'omit',
    body: JSON.stringify(data), signal: AbortSignal.timeout(timeout),
  });
  return Object.assign(await r.json(), { status: r.status });
}

async function hmac(token, text) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey('raw', enc.encode(token), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign('HMAC', key, enc.encode(text));
  return [...new Uint8Array(sig)].map(b => b.toString(16).padStart(2, '0')).join('');
}

// ready : Lasso a autorisé ce navigateur et prouvé qu'il connaît le jeton ; waiting : il attend
// la réponse de l'utilisateur ; pair : autorisation à demander ; offline : Lasso ne répond pas.
async function status() {
  const { client, token } = await chrome.storage.local.get(['client', 'token']);
  const ping = async port => {
    const nonce = hex(16);
    const r = await post(port, '/ping', { client: client || '', nonce });
    if (r.app !== 'lasso') throw new Error('not lasso');
    if (!r.known) return { state: r.waiting ? 'waiting' : 'pair', port };
    if (!token || r.proof !== await hmac(token, 'lasso:' + nonce)) throw new Error('bad proof');
    return { state: 'ready', port };
  };
  let res;
  try { res = await Promise.any(PORTS.map(ping)); } catch { return { state: 'offline' }; }
  if (res.state === 'waiting') res.code = (await chrome.storage.session.get('code')).code || '';
  return res;
}

async function pair() {
  const st = await status();
  if (st.state !== 'pair') return st;
  const { client = hex(16) } = await chrome.storage.local.get('client');
  const token = hex(32);
  const code = String(1000 + crypto.getRandomValues(new Uint32Array(1))[0] % 9000);
  await chrome.storage.local.set({ client, token });
  await chrome.storage.session.set({ code });
  const r = await post(st.port, '/pair', { client, token, code });
  if (!r.pending) return { state: 'error', error: r.error };
  badge(code, '#8a5a3c');   // reste lisible quand la fenêtre se ferme
  watchPairing();
  return { state: 'waiting', code };
}

// Retire le code de l'icône une fois la réponse donnée dans Lasso. L'appel à fetch à chaque
// tour évite que le navigateur n'endorme l'extension entre-temps.
async function watchPairing() {
  let st = { state: 'waiting' };
  while (st.state === 'waiting') {
    await new Promise(r => setTimeout(r, 1500));
    st = await status();
  }
  if (st.state === 'ready') badge('✓', '#3f7d54'); else badge('');
}

function badge(text, color) {
  chrome.action.setBadgeText({ text });
  if (color) {
    chrome.action.setBadgeBackgroundColor({ color });
    chrome.action.setBadgeTextColor({ color: '#ffffff' });
  }
}

// Envoi demandé par la fenêtre, gardé le temps que l'utilisateur réponde à la demande d'accès au
// site. La fenêtre et permissions.onAdded peuvent le déclencher tous les deux : le premier
// arrivé le prend.
let turn = Promise.resolve();
function takePending() {
  const p = turn.then(async () => {
    const { pending } = await chrome.storage.session.get('pending');
    if (pending) await chrome.storage.session.remove('pending');
    return pending && Date.now() - pending.at < 120000 ? pending : null;
  });
  turn = p.catch(() => {});
  return p;
}

let sending = null, last = { state: 'error' };
function flush() {
  return sending || (sending = send().finally(() => { sending = null; }));
}
async function send() {
  const p = await takePending();
  if (!p) return last;   // déjà parti par permissions.onAdded : son résultat
  let res;
  try {
    const st = await status();
    if (st.state !== 'ready') return st;
    let cookies = [];
    if (p.site) {
      const stores = await chrome.cookies.getAllCookieStores();
      const store = stores.find(s => s.tabIds.includes(p.tabId));   // fenêtre privée : ses propres cookies
      cookies = await chrome.cookies.getAll({ domain: p.site, ...(store ? { storeId: store.id } : {}) });
    }
    const { client, token } = await chrome.storage.local.get(['client', 'token']);
    const r = await post(st.port, '/download', {
      url: p.url, start: p.start,
      cookies: cookies.map(({ domain, name, value, path, secure, hostOnly, expirationDate }) =>
        ({ domain, name, value, path, secure, hostOnly, expirationDate })),
    }, { 'X-Lasso-Client': client, 'X-Lasso-Token': token }, 10000);
    res = r.ok ? { state: 'sent', duplicate: !!r.duplicate } : { state: 'error', error: r.error };
  } catch (e) {
    res = { state: 'error', error: String(e && e.message) };
  }
  badge(res.state === 'sent' ? '✓' : '!', res.state === 'sent' ? '#3f7d54' : '#b3403a');
  return last = res;
}

chrome.permissions.onAdded.addListener(() => { flush(); });
chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  const run = { status, pair, flush }[msg];
  if (!run || sender.id !== chrome.runtime.id) return false;
  run().then(reply, e => reply({ state: 'error', error: String(e && e.message) }));
  return true;   // réponse asynchrone
});
