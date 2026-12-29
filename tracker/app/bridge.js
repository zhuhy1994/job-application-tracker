/* The tracker view's bridge (see tracker/app/__init__.py).

   The dashboard page was written for a small document-database API: window.claude.use('db') gives a db with
   db.collection(name).onSnapshot(ok, err), db.doc('meta/sync').onSnapshot(ok, err), and, for the owner's posting
   statuses, db.collection('posting-calls').doc(id).set(value) / .delete(). This file provides exactly that API,
   backed by the tracker's own tools, so the page itself runs unchanged.

   Transport, chosen by window.__TRACKER_MODE:
   - "mcp":  inside an MCP host (Antigravity, or any app that draws MCP Apps). JSON-RPC 2.0 over postMessage with the host, as the MCP Apps
             specification (2026-01-26) defines it: ui/initialize {appInfo, appCapabilities, protocolVersion}, then
             ui/notifications/initialized, then tools/call. No SDK is bundled: the page needs four messages, and a
             bundle would be the largest file here. The field names follow the SDK's types exactly, because a host
             validates them: an earlier version sent clientInfo for appInfo, the host refused the handshake, and the
             page stayed blank (tests/test_bridge.py now plays a strict host).
             If the host refuses or never answers, the page says so instead of staying blank.
   - "http": in a browser, served by `python -m tracker serve`. POST api/call with the session token.
   - "static": a self-contained page written by `python -m tracker site` (the public demo). The data is baked into
             the page (window.__TRACKER_DATA); nothing is sent anywhere. A posting status the visitor sets is kept
             in this browser's localStorage only, and a line on the page says so.

   The host keeps no live subscription for us, so the bridge reloads the data when the view becomes visible again,
   every minute while it is visible, and after every saved change. */
(function () {
  'use strict';
  var MODE = window.__TRACKER_MODE, TOKEN = window.__TRACKER_TOKEN || '';
  var PROTOCOL = '2026-01-26';

  /* ---------- transport ---------- */
  var nextId = 1, pending = {}, ready = null, host = null;
  // Messages name the host as it introduced itself in the handshake (hostInfo.name), and the assistant from the
  // owner's profile, so a stranger in another app never reads another product's name. Before the handshake
  // answers, the host is just "your AI app".
  function hostName() { return (host && host.hostInfo && host.hostInfo.name) || 'Your AI app'; }
  function assistantName() { return (window.__TRACKER_PROFILE || {}).assistant || 'your assistant'; }
  function post(msg) { window.parent.postMessage(msg, '*'); }
  function rpc(method, params) {
    return new Promise(function (resolve, reject) {
      var id = nextId++;
      pending[id] = { resolve: resolve, reject: reject };
      post({ jsonrpc: '2.0', id: id, method: method, params: params || {} });
    });
  }
  if (MODE === 'mcp') {
    window.addEventListener('message', function (e) {
      if (e.source !== window.parent) return;          // only the host speaks to the view
      var m = e.data;
      if (!m || m.jsonrpc !== '2.0') return;
      if (m.id != null && !m.method && pending[m.id]) { // a reply to one of our requests
        var p = pending[m.id]; delete pending[m.id];
        if (m.error) p.reject(m.error); else p.resolve(m.result);
        return;
      }
      if (m.id != null && m.method) post({ jsonrpc: '2.0', id: m.id, result: {} }); // host requests (ping, teardown)
      // tool-input / tool-result / host-context notifications need no answer: the page loads its data itself
    });
  }
  function start() {
    if (ready) return ready;
    if (MODE !== 'mcp') { ready = Promise.resolve(); return ready; }
    var answered = false;
    ready = rpc('ui/initialize', {
      appInfo: { name: 'job-tracker-dashboard', version: '30.0.0' },
      appCapabilities: {},
      protocolVersion: PROTOCOL
    }).then(function (result) {
      answered = true;
      host = result || {};
      post({ jsonrpc: '2.0', method: 'ui/notifications/initialized', params: {} });
      watchSize();
    }, function (e) {
      answered = true;
      notice(hostName() + ' refused the tracker view\'s handshake' + (e && e.message ? ': ' + e.message : '') + '.');
      throw e;
    });
    setTimeout(function () { if (!answered) notice('No answer from ' + hostName().replace(/^Your/, 'your') + ' after 10 seconds.'); }, 10000);
    return ready;
  }
  // a visible reason instead of a blank page, with the way round it
  function notice(text) {
    if (!document.body) { document.addEventListener('DOMContentLoaded', function () { notice(text); }); return; }
    if (window.console) console.warn('tracker: ' + text);
    var el = document.getElementById('tracker-bridge-notice') || document.createElement('div');
    el.id = 'tracker-bridge-notice';
    el.setAttribute('role', 'alert');
    el.style.cssText = 'margin:16px;padding:12px 14px;border-radius:10px;background:#fff4e5;color:#5c3b00;' +
      'font:14px/1.45 -apple-system,BlinkMacSystemFont,sans-serif;border:1px solid #f0c36d';
    el.textContent = text + ' To see which step stops, ask ' + assistantName() + ': "check the tracker view".';
    if (!el.parentNode) document.body.insertBefore(el, document.body.firstChild);
  }
  /* ---------- static mode: data in the page, statuses in this browser only ---------- */
  var DEMO_KEY = 'tracker-demo-calls';
  function demoCalls() { try { return JSON.parse(localStorage.getItem(DEMO_KEY) || '{}') || {}; } catch (e) { return {}; } }
  function staticTool(name, args) {
    var base = window.__TRACKER_DATA || { meta: {}, collections: {}, calls: {} };
    if (name === 'tracker_data') {
      var calls = {}, own = demoCalls(), k;
      for (k in base.calls) if (Object.prototype.hasOwnProperty.call(base.calls, k)) calls[k] = base.calls[k];
      for (k in own) if (Object.prototype.hasOwnProperty.call(own, k)) { if (own[k]) calls[k] = own[k]; else delete calls[k]; }
      return Promise.resolve({ structuredContent: { meta: base.meta, collections: base.collections, calls: calls, readonly: false } });
    }
    if (name === 'set_posting_status') {
      var c = demoCalls(), today = (window.__TRACKER_TODAY || new Date().toISOString().slice(0, 10));
      c[args.posting_id] = args.status === 'clear' ? null : { s: args.status, d: today, at: new Date().toISOString() };
      try { localStorage.setItem(DEMO_KEY, JSON.stringify(c)); } catch (e) { /* private mode: kept until reload */ }
      return Promise.resolve({ content: [{ type: 'text', text: 'Saved in this browser only (demo).' }] });
    }
    return Promise.resolve({ isError: true, content: [{ type: 'text', text: name + ' is not part of the demo' }] });
  }
  // the public demo's own frame: a note on what it is (above the page), a light/dark switch and a credit line (below
  // the Key). Only the static demo gets these; the owner's own view in a panel or browser never does.
  var REPO = 'https://github.com/zhuhy1994/job-application-tracker';
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function demoTheme() {
    var t = null, m = /[?&]theme=(dark|light)\b/.exec(location.search || '');
    try { t = m ? m[1] : localStorage.getItem('tracker-demo-theme'); } catch (e) { t = m ? m[1] : null; }
    if (t === 'dark' || t === 'light') document.documentElement.setAttribute('data-theme', t);
  }
  function isDark() {
    var t = document.documentElement.getAttribute('data-theme');
    return t ? t === 'dark' : !!(window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
  }
  function demoBanner() {
    if (!document.body) { document.addEventListener('DOMContentLoaded', demoBanner); return; }
    var css = document.createElement('style');
    css.textContent = '#tracker-demo-note{max-width:1120px;margin:0 auto 20px;padding:10px 14px;border-radius:12px;' +
      'background:var(--accent-soft);border:1px solid color-mix(in srgb,var(--accent) 28%,transparent);color:var(--ink);' +
      'font-size:14px;line-height:1.45;display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px}' +
      '#tracker-demo-note .dn-t{flex:1 1 320px}#tracker-demo-note .dn-a{display:flex;gap:16px;align-items:center}' +
      '#tracker-demo-note a,#tracker-demo-note button{color:var(--accent);font:inherit;font-weight:600;text-decoration:none;' +
      'background:none;border:0;padding:0;cursor:pointer;min-height:24px}' +
      '#tracker-demo-note a:hover,#tracker-demo-note button:hover{text-decoration:underline}' +
      '#tracker-demo-note a:focus-visible,#tracker-demo-note button:focus-visible,#tracker-demo-foot a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}' +
      '#tracker-demo-foot{max-width:1120px;margin:24px auto 0;color:var(--ink-2);font-size:13px;line-height:1.5;text-align:center}' +
      '#tracker-demo-foot p{margin:0}#tracker-demo-foot a{color:inherit}' +
      '@media (max-width:640px){#tracker-demo-note .dn-a{flex:1 1 100%;justify-content:space-between}' +
      '#tracker-demo-note a,#tracker-demo-note button{min-height:44px;display:inline-flex;align-items:center}' +
      '#tracker-demo-foot .dn-sep{display:none}#tracker-demo-foot .dn-l{display:block}#tracker-demo-foot .dn-l::first-letter{text-transform:uppercase}}';
    document.head.appendChild(css);
    var d = window.__TRACKER_TODAY || '', when = /^\d{4}-\d{2}-\d{2}$/.test(d) ? ', as of ' + (+d.slice(8)) + ' ' + MON[+d.slice(5, 7) - 1] : '';
    var el = document.createElement('div');
    el.id = 'tracker-demo-note';
    el.setAttribute('role', 'note');
    el.innerHTML = '<span class="dn-t"></span><span class="dn-a"><button type="button" class="dn-th"></button>' +
      '<a href="' + REPO + '">See the code on GitHub \u2192</a></span>';
    el.querySelector('.dn-t').textContent = 'Demo with made-up data' + when + '. Changes stay in this browser.';
    var th = el.querySelector('.dn-th');
    function label() { th.textContent = isDark() ? 'Light mode' : 'Dark mode'; }
    th.addEventListener('click', function () {
      var t = isDark() ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', t);
      try { localStorage.setItem('tracker-demo-theme', t); } catch (e) { /* private mode: this visit only */ }
      label();
    });
    label();
    document.body.insertBefore(el, document.body.firstChild);
    var foot = document.createElement('footer');
    foot.id = 'tracker-demo-foot';
    foot.innerHTML = '<p><span class="dn-l">Job application tracker</span><span class="dn-sep"> \u00b7 </span>' +
      '<span class="dn-l">designed by Huaying, built with Claude</span></p>' +
      '<p>\u00a9 2026 Huaying \u00b7 <a href="' + REPO + '/blob/main/LICENSE">MIT licence</a>: use, change and share it freely, keeping the copyright notice.</p>';
    function placeFoot() {  // under the page itself: the page is not parsed yet when this script runs
      var main = document.querySelector('main');
      if (main && main.parentNode) main.parentNode.insertBefore(foot, main.nextSibling); else document.body.appendChild(foot);
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', placeFoot); else placeFoot();
  }
  if (MODE === 'static') demoTheme();
  if (MODE === 'static') demoBanner();
  function callTool(name, args) {
    if (MODE === 'static') return staticTool(name, args || {});
    if (MODE === 'http') {
      return fetch('api/call', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Tracker-Token': TOKEN },
        body: JSON.stringify({ name: name, arguments: args || {} })
      }).then(function (r) { return r.json(); });
    }
    return start().then(function () { return rpc('tools/call', { name: name, arguments: args || {} }); })
      .then(null, function (e) { if (host && !(e && e.code === 'unavailable')) notice(hostName() + ' did not run ' + name + (e && e.message ? ': ' + e.message : '') + '.'); throw e; });
  }
  function textOf(r) { return (r && r.content && r.content[0] && r.content[0].text) || 'no answer'; }
  // inline views size to their content: tell the host when the page's height changes
  function watchSize() {
    if (!window.ResizeObserver) return;
    var last = 0;
    new ResizeObserver(function () {
      var h = Math.ceil(document.documentElement.scrollHeight);
      if (h === last) return;
      last = h;
      post({ jsonrpc: '2.0', method: 'ui/notifications/size-changed', params: { width: document.documentElement.clientWidth, height: h } });
    }).observe(document.documentElement);
  }

  /* ---------- links ----------
     The host draws the view in a sandboxed frame, which opens no link by itself: a click on a job link in the
     postings log did nothing. In an MCP host each click on an http(s) link asks the host to open it (ui/open-link,
     MCP Apps specification). If the host refuses or does not answer within 3 seconds, the link is copied and a short
     note shows it, so it can still be pasted into a browser. */
  function linkNote(url, copied) {
    var el = document.getElementById('tracker-link-note') || document.createElement('div');
    el.id = 'tracker-link-note';
    el.setAttribute('role', 'status');
    el.style.cssText = 'position:fixed;left:12px;right:12px;bottom:12px;z-index:99;padding:10px 12px;border-radius:10px;' +
      'background:#1f2937;color:#fff;font:13px/1.45 -apple-system,BlinkMacSystemFont,sans-serif;word-break:break-all;user-select:all';
    el.textContent = hostName() + (copied ? ' did not open the link, so it was copied: ' : ' did not open the link. Copy it from here: ') + url;
    if (!el.parentNode) document.body.appendChild(el);
    clearTimeout(linkNote.t);
    linkNote.t = setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 12000);
  }
  function copyLink(url) {
    var done = function () { linkNote(url, true); }, failed = function () { linkNote(url, false); };
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(url).then(done, failed); return; }
    } catch (e) { /* fall through */ }
    failed();
  }
  function openLink(url) {
    var settled = false;
    var give = function () { if (!settled) { settled = true; copyLink(url); } };
    setTimeout(give, 3000);
    start().then(function () { return rpc('ui/open-link', { url: url }); })
      .then(function (r) { if (r && r.isError) give(); else settled = true; }, give);
  }
  if (MODE === 'mcp') {
    document.addEventListener('click', function (e) {
      var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
      if (!a || !/^https?:\/\//i.test(a.href || '')) return;
      e.preventDefault();
      openLink(a.href);
    }, true);
  }

  /* ---------- the database API the page uses ---------- */
  var listeners = {}, data = null, loading = null, shown = null; // shown: the answer the page last drew, as text
  function snapshot(key) {
    if (key === 'doc:meta/sync') return { exists: !!data.meta, data: function () { return data.meta; } };
    var docs = key === 'posting-calls'
      ? Object.keys(data.calls).map(function (id) { return { id: id, data: function () { return data.calls[id]; } }; })
      : (data.collections[key] || []).map(function (d) { return { id: d.id, data: function () { return d.data; } }; });
    return { docs: docs };
  }
  function deliver(key, l) {
    // a read-only view refuses the statuses collection, so the page shows statuses without the control
    if (key === 'posting-calls' && data.readonly) { if (l.err) l.err({ code: 'not_granted' }); return; }
    l.ok(snapshot(key));
  }
  function fire() { Object.keys(listeners).forEach(function (k) { listeners[k].forEach(function (l) { deliver(k, l); }); }); }
  function fail(e) {
    if (window.console) console.warn('tracker: could not load the data', e);
    shown = null; // the page now shows an error, so the next answer is delivered even if nothing changed
    Object.keys(listeners).forEach(function (k) { listeners[k].forEach(function (l) { if (l.err) l.err({ code: 'unavailable' }); }); });
  }
  function load() {
    if (loading) return loading;
    loading = callTool('tracker_data', {}).then(function (r) {
      loading = null;
      if (!r || r.isError || !r.structuredContent) throw { code: 'unavailable', message: textOf(r) };
      data = r.structuredContent;
      // This runs every minute. The page redraws on every delivery, which closes an open status menu, so an answer that
      // is the same as the last one is not delivered again.
      var text = JSON.stringify(data);
      if (text !== shown) { shown = text; fire(); }
    }, function (e) { loading = null; throw e; });
    loading.catch(fail);
    return loading;
  }
  function listen(key, ok, err) {
    var l = { ok: ok, err: err };
    (listeners[key] = listeners[key] || []).push(l);
    if (data) setTimeout(function () { deliver(key, l); }, 0); else load();
    return function () { listeners[key] = (listeners[key] || []).filter(function (x) { return x !== l; }); };
  }
  function write(id, value) {
    var status = value ? value.s : 'clear';
    return callTool('set_posting_status', { posting_id: id, status: status }).then(function (r) {
      if (!r || r.isError) {
        var t = textOf(r);
        if (window.console) console.warn('tracker: ' + t);
        throw { code: /read-only/.test(t) ? 'not_granted' : 'failed', message: t };
      }
      return load().catch(function () {}); // saved either way; a failed reload is shown by the page
    });
  }
  var db = {
    collection: function (name) {
      return {
        onSnapshot: function (ok, err) { return listen(name, ok, err); },
        doc: function (id) {
          return {
            set: function (value) { return write(id, value); },
            delete: function () { return write(id, null); }
          };
        }
      };
    },
    doc: function (path) { return { onSnapshot: function (ok, err) { return listen('doc:' + path, ok, err); } }; }
  };
  window.claude = { use: function () { return start().then(function () { return db; }); } };

  // keep the view current without a live subscription
  document.addEventListener('visibilitychange', function () { if (!document.hidden && data) load(); });
  setInterval(function () { if (!document.hidden && data) load(); }, 60000);
})();
