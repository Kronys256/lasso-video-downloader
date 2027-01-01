const main = document.getElementById('main');
document.documentElement.lang = chrome.i18n.getUILanguage();

const t = (key, vars = {}) => chrome.i18n.getMessage(key).replace(/\{(\w+)\}/g, (m, k) => vars[k] ?? m);
const ask = msg => chrome.runtime.sendMessage(msg);

function el(tag, props = {}, ...children) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...children);
  return e;
}
const show = (...nodes) => main.replaceChildren(...nodes);
const text = (key, vars, className = '') => el('p', { className, textContent: t(key, vars) });
const button = (key, onclick, primary) => el('button', { type: 'button', textContent: t(key), onclick, className: primary ? 'primary' : '' });

// Domaine du site, sous-domaines compris : www.reddit.com -> reddit.com, news.bbc.co.uk -> bbc.co.uk
const SECOND_LEVEL = new Set(['ac', 'co', 'com', 'edu', 'go', 'gob', 'gouv', 'gov', 'ne', 'net', 'or', 'org']);
function siteOf(host) {
  if (/^[\d.]+$/.test(host) || host.includes(':') || !host.includes('.')) return host;
  const parts = host.split('.');
  const wide = parts.length > 2 && parts.at(-1).length === 2 && SECOND_LEVEL.has(parts.at(-2));
  return parts.slice(wide ? -3 : -2).join('.');
}

// Adresse IP ou nom seul (localhost) : pas de sous-domaines
const pattern = s => /^[\d.]+$/.test(s) || !s.includes('.') ? `*://${s}/*` : `*://*.${s}/*`;

let tab, site;

async function refresh() {
  const st = await ask('status');
  if (st.state === 'ready') showSend();
  else if (st.state === 'waiting') showCode(st.code);
  else if (st.state === 'pair') show(text('connectMsg'), button('connect', connect, true));
  else show(text('offline'), button('retry', refresh, true));
}

async function connect() {
  const r = await ask('pair');
  if (r.state === 'waiting') showCode(r.code);
  else if (r.state === 'error') show(text('failed', {}, 'bad'), button('retry', refresh, true));
  else refresh();
}

function showCode(code) {
  show(text('waiting'), el('div', { className: 'code', textContent: code }));
  setTimeout(async () => {
    const st = await ask('status');
    if (st.state === 'waiting') showCode(st.code); else refresh();
  }, 1000);
}

async function showSend() {
  chrome.action.setBadgeText({ text: '' });
  if (!site) return show(text('nopage'));
  // Jamais coché d'office : le choix est retenu pour chaque site (setSite)
  const { sites = [] } = await chrome.storage.local.get('sites');
  const allowed = await chrome.permissions.contains({ origins: [pattern(site)] });
  const tip = el('span', { className: 'muted' });
  const paint = () => { tip.textContent = t(box.checked ? 'cookiesWarn' : 'cookiesTip'); };
  const box = el('input', { type: 'checkbox', checked: allowed && sites.includes(site), onchange: paint });
  paint();
  const go = start => () => send(start, box.checked);
  show(el('p', { className: 'page', textContent: tab.title || tab.url, title: tab.url }),
    el('label', {}, box, el('span', {}, t('cookies', { site }), el('br'), tip)),
    el('div', { className: 'actions' }, button('download', go(true), true), button('queue', go(false))),
    ...(allowed ? [el('button', { type: 'button', className: 'link', textContent: t('forget', { site }), onclick: forget })] : []));
}

async function setSite(on) {
  const { sites = [] } = await chrome.storage.local.get('sites');
  await chrome.storage.local.set({ sites: [...sites.filter(s => s !== site), ...(on ? [site] : [])] });
}

// Le navigateur redemandera son accord au prochain envoi de cookies de ce site
async function forget() {
  await chrome.permissions.remove({ origins: [pattern(site)] });
  await setSite(false);
  refresh();
}

async function send(start, withCookies) {
  for (const b of main.querySelectorAll('button, input')) b.disabled = true;
  // Noté d'abord : la demande d'accès peut fermer cette fenêtre, background.js prend alors le relais
  const saved = Promise.all([setSite(withCookies), chrome.storage.session.set({
    pending: { url: tab.url, tabId: tab.id, start, site: withCookies ? site : '', at: Date.now() } })]);
  if (withCookies) {
    // Sans await avant : le navigateur n'accepte cette demande qu'en réponse directe au clic
    const allowed = await chrome.permissions.request({ origins: [pattern(site)] }).catch(() => false);
    if (!allowed) {
      await chrome.storage.session.remove('pending');
      return show(text('denied', { site }, 'bad'), button('back', refresh, true));
    }
  }
  await saved;
  const r = await ask('flush');
  if (r.state === 'sent') show(text(r.duplicate ? 'duplicate' : 'sent', {}, 'ok'));
  else if (r.state === 'error') show(text(r.error === 'ytdlp' ? 'noytdlp' : 'failed', {}, 'bad'), button('back', refresh, true));
  else refresh();
}

(async () => {
  [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  try {
    const u = new URL(tab.url);
    if (/^https?:$/.test(u.protocol)) site = siteOf(u.hostname);
  } catch { /* page interne du navigateur : pas d'adresse */ }
  refresh();
})();
