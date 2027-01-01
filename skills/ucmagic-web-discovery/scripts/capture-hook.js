// Paste into the logged-in unknowncyber.com tab (Claude in Chrome: javascript_tool).
// Records every call the web app makes to *.unknowncyber.com: method, URL, body
// (first 2000 chars; multipart shows field names only), status and the first 300
// chars of the response. Request headers are NOT recorded, so the session token
// never leaves the page. Survives in-app navigation; a full page reload removes it.
// Read it back with:
//   window.__ucmagicLog.map(e => { const u = new URL(e.url);
//     return `${e.method} ${e.status} ${u.pathname} params=[${[...u.searchParams.keys()]}] body=${e.body}`; })
(() => {
  if (globalThis.__ucmagicLog) return 'already installed';
  globalThis.__ucmagicLog = [];
  const keep = (url) => /unknowncyber\.com/.test(url);
  const open = XMLHttpRequest.prototype.open;
  const send = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function (method, url) {
    this.__uc = { method, url: String(url) };
    return open.apply(this, arguments);
  };
  XMLHttpRequest.prototype.send = function (body) {
    const entry = this.__uc;
    if (entry && keep(entry.url)) {
      entry.body =
        typeof body === 'string' ? body.slice(0, 2000)
        : body instanceof FormData ? [...body.keys()].join(',') + ' (multipart)'
        : body == null ? null : String(body).slice(0, 200);
      this.addEventListener('loadend', () => {
        entry.status = this.status;
        entry.response = String(this.responseText || '').slice(0, 300);
        globalThis.__ucmagicLog.push(entry);
      });
    }
    return send.apply(this, arguments);
  };
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async function (input, init) {
    const url = typeof input === 'string' ? input : input.url;
    const response = await originalFetch.apply(this, arguments);
    if (keep(url)) {
      globalThis.__ucmagicLog.push({
        method: (init && init.method) || 'GET',
        url,
        body: init && typeof init.body === 'string' ? init.body.slice(0, 2000) : null,
        status: response.status,
        via: 'fetch',
      });
    }
    return response;
  };
  return 'installed';
})();
