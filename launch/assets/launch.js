/* Ranran's launch pad: lock screen, encryption, encrypted sync with Supabase, page shell. */
(function () {
  'use strict';

  var CFG = window.LAUNCH_CONFIG;
  var UNLOCK_KEY = 'launch.unlock.v1';
  var CACHE_KEY = 'launch.cache.v1';
  var ITER = 310000;
  var te = new TextEncoder(), td = new TextDecoder();

  /* ---------- small helpers ---------- */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function el(tag, attrs, html) {
    var n = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (html != null) n.innerHTML = html;
    return n;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function safeUrl(u) {
    u = String(u || '').trim();
    if (!u) return '';
    if (/^\/(?!\/)/.test(u)) return u;
    if (/^[\w.+-]+@[\w-]+\.[\w.-]+$/.test(u)) return 'mailto:' + u;
    if (!/^[a-z][a-z0-9+.-]*:/i.test(u)) u = 'https://' + u;
    return /^(https?:|mailto:)/i.test(u) ? u : '';
  }
  // Escapes text and turns URLs, e-mail addresses and [text](url) into links.
  function linkify(s) {
    var out = '', re = /\[([^\]]+)\]\(([^)\s]+)\)|(https?:\/\/[^\s<]+[^\s<.,;:!?)\]'"])|([\w.+-]+@[\w-]+\.[\w.-]*\w)/g, last = 0, m;
    s = String(s == null ? '' : s);
    while ((m = re.exec(s))) {
      out += esc(s.slice(last, m.index));
      var text = m[1] || m[3] || m[4], href = safeUrl(m[2] || m[3] || m[4]);
      out += href ? '<a href="' + esc(href) + '" target="_blank" rel="noopener">' + esc(text) + '</a>' : esc(m[0]);
      last = re.lastIndex;
    }
    return out + esc(s.slice(last));
  }
  function uid() {
    var a = crypto.getRandomValues(new Uint8Array(8)), s = '';
    for (var i = 0; i < a.length; i++) s += 'abcdefghijkmnpqrstuvwxyz23456789'[a[i] % 32];
    return s;
  }
  function lsGet(k) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : null; } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage blocked */ } }
  function lsDel(k) { try { localStorage.removeItem(k); } catch (e) { /* ignore */ } }

  /* ---------- dates ---------- */
  function todayISO() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function daysUntil(iso) {
    if (!iso) return null;
    var p = iso.split('-').map(Number), t = new Date(), a = Date.UTC(p[0], p[1] - 1, p[2]);
    var b = Date.UTC(t.getFullYear(), t.getMonth(), t.getDate());
    return Math.round((a - b) / 86400000);
  }
  function fmtDue(iso) {
    var p = iso.split('-').map(Number), d = new Date(p[0], p[1] - 1, p[2]);
    var sameYear = d.getFullYear() === new Date().getFullYear();
    return d.toLocaleDateString('en-GB', sameYear ? { day: 'numeric', month: 'short' } : { day: 'numeric', month: 'short', year: 'numeric' });
  }
  function relDue(iso) {
    var n = daysUntil(iso);
    if (n === 0) return 'today';
    if (n === 1) return 'tomorrow';
    if (n === -1) return 'yesterday';
    if (n < 0) return -n + ' days ago';
    if (n < 14) return 'in ' + n + ' days';
    if (n < 63) return 'in ' + Math.round(n / 7) + ' weeks';
    return 'in ' + Math.round(n / 30) + ' months';
  }
  function dueClass(iso, done) {
    if (!iso || done) return '';
    var n = daysUntil(iso);
    return n < 0 ? 'overdue' : n <= 3 ? 'soon' : n <= 10 ? 'near' : '';
  }
  function isoWeek(d) {
    var t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    var day = t.getUTCDay() || 7;
    t.setUTCDate(t.getUTCDate() + 4 - day);
    var y0 = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
    return Math.ceil(((t - y0) / 86400000 + 1) / 7);
  }

  /* ---------- crypto ---------- */
  function b64(buf) {
    var u = new Uint8Array(buf), s = '';
    for (var i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
    return btoa(s);
  }
  function unb64(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
  function hex(buf) { return Array.prototype.map.call(new Uint8Array(buf), function (b) { return b.toString(16).padStart(2, '0'); }).join(''); }

  function derive(password) {
    return crypto.subtle.importKey('raw', te.encode(password), 'PBKDF2', false, ['deriveBits']).then(function (base) {
      function bits(salt) {
        return crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: te.encode(salt), iterations: ITER }, base, 256);
      }
      return Promise.all([bits('ranranli.net/launch|token|v1'), bits('ranranli.net/launch|key|v1')]);
    }).then(function (r) { return { token: hex(r[0]), key: b64(r[1]) }; });
  }
  var keyCache = {};
  function aesKey(keyB64) {
    if (!keyCache[keyB64]) keyCache[keyB64] = crypto.subtle.importKey('raw', unb64(keyB64), 'AES-GCM', false, ['encrypt', 'decrypt']);
    return keyCache[keyB64];
  }
  function encrypt(obj, keyB64) {
    var iv = crypto.getRandomValues(new Uint8Array(12));
    return aesKey(keyB64).then(function (k) {
      return crypto.subtle.encrypt({ name: 'AES-GCM', iv: iv }, k, te.encode(JSON.stringify(obj)));
    }).then(function (ct) { return 'v1.' + b64(iv) + '.' + b64(ct); });
  }
  function decrypt(blob, keyB64) {
    var parts = String(blob).split('.');
    return aesKey(keyB64).then(function (k) {
      return crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(parts[1]) }, k, unb64(parts[2]));
    }).then(function (pt) { return JSON.parse(td.decode(pt)); });
  }

  /* ---------- Supabase ---------- */
  function rpc(name, body, keepalive) {
    return fetch(CFG.supabaseUrl + '/rest/v1/rpc/' + name, {
      method: 'POST',
      keepalive: !!keepalive,
      headers: { apikey: CFG.supabaseKey, 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(body)
    }).then(function (r) {
      return r.text().then(function (t) {
        var j = t ? JSON.parse(t) : null;
        if (!r.ok) {
          var err = new Error((j && j.message) || ('Request failed (' + r.status + ')'));
          err.code = j && j.code; err.status = r.status;
          throw err;
        }
        return j;
      });
    });
  }
  function fetchVault(token) {
    return rpc('launch_get', { p_id: CFG.vaultId, p_token: token }).then(function (rows) { return rows && rows[0] ? rows[0] : null; });
  }

  /* ---------- the document: columns, cards, settings ---------- */
  // card: { id, col, title, link, due, next, note, prio 0-4, done, doneAt, order, at, del }
  // idea: { id, title, html, created, edited, by, at, del }  (research ideas; see ideas.js and launch/tools/add-idea.mjs)
  function mergeDocs(a, b) {
    var out = { v: 1 };
    ['cards', 'vibes', 'focus', 'ai', 'ideas'].forEach(function (key) {
      var A = a[key] || {}, B = b[key] || {}, m = {};
      Object.keys(Object.assign({}, A, B)).forEach(function (id) {
        var x = A[id], y = B[id];
        m[id] = !x ? y : !y ? x : ((y.at || 0) > (x.at || 0) ? y : x);
      });
      out[key] = m;
    });
    var ca = (a.columnsAt || 0) >= (b.columnsAt || 0);
    out.columns = ca ? a.columns : b.columns; out.columnsAt = ca ? a.columnsAt : b.columnsAt;
    var sa = (a.settingsAt || 0) >= (b.settingsAt || 0);
    out.settings = sa ? a.settings : b.settings; out.settingsAt = sa ? a.settingsAt : b.settingsAt;
    return out;
  }

  var Store = {
    doc: null, rev: 0, dirty: false, saving: false, again: false, timer: null, listeners: [], status: 'saved',
    unlock: null,
    on: function (fn) { var l = this.listeners; l.push(fn); return function () { var i = l.indexOf(fn); if (i !== -1) l.splice(i, 1); }; },
    emit: function (why) { var self = this; this.listeners.forEach(function (fn) { fn(self.doc, why); }); },
    setStatus: function (s) {
      this.status = s;
      var n = $('#syncStatus');
      if (!n) return;
      var map = { saved: 'Saved', saving: 'Saving…', offline: 'Offline · kept on this device', error: 'Couldn’t save · retrying' };
      n.textContent = map[s] || s;
      n.className = 'sync ' + s;
      fitTop();
    },
    cacheLocal: function () {
      var self = this;
      return encrypt(this.doc, this.unlock.key).then(function (blob) { lsSet(CACHE_KEY, { blob: blob, rev: self.rev, dirty: self.dirty }); });
    },
    change: function () {
      this.dirty = true;
      this.emit('local');
      this.cacheLocal();
      this.setStatus('saving');
      clearTimeout(this.timer);
      var self = this;
      this.timer = setTimeout(function () { self.save(); }, 700);
    },
    save: function () {
      var self = this;
      if (!this.dirty || !this.unlock) return Promise.resolve();
      if (this.saving) { this.again = true; return Promise.resolve(); }
      this.saving = true;
      this.setStatus('saving');
      var snapshot = this.doc;
      return encrypt(snapshot, this.unlock.key).then(function (blob) {
        return rpc('launch_put', { p_id: CFG.vaultId, p_token: self.unlock.token, p_blob: blob, p_rev: self.rev });
      }).then(function (res) {
        if (res > 0) {
          self.rev = res;
          if (self.doc === snapshot) self.dirty = false;
          return null;
        }
        // Someone saved from another device in between: merge and try again.
        return fetchVault(self.unlock.token).then(function (row) {
          if (!row) throw Object.assign(new Error('not allowed'), { code: '28000' });
          return decrypt(row.blob, self.unlock.key).then(function (remote) {
            self.doc = mergeDocs(self.doc, remote);
            self.rev = row.rev;
            self.emit('remote');
            self.again = true;
          });
        });
      }).then(function () {
        self.saving = false;
        self.cacheLocal();
        if (self.again) { self.again = false; self.dirty = true; return self.save(); }
        self.setStatus(self.dirty ? 'saving' : 'saved');
      }).catch(function (e) {
        self.saving = false;
        if (e && e.code === '28000') { Launch.lock('Your password changed. Please unlock again.'); return; }
        self.setStatus(navigator.onLine === false ? 'offline' : 'error');
        clearTimeout(self.timer);
        self.timer = setTimeout(function () { self.save(); }, 15000);
      });
    },
    refresh: function () {
      var self = this;
      if (!this.unlock || this.saving) return Promise.resolve();
      return fetchVault(this.unlock.token).then(function (row) {
        if (!row) { Launch.lock('Please unlock again.'); return; }
        if (row.rev === self.rev) return;
        return decrypt(row.blob, self.unlock.key).then(function (remote) {
          self.doc = self.dirty ? mergeDocs(self.doc, remote) : remote;
          self.rev = row.rev;
          self.emit('remote');
          self.cacheLocal();
          if (self.dirty) self.save();
        });
      }).catch(function () { self.setStatus('offline'); });
    },

    /* mutations */
    cardsIn: function (col) {
      var d = this.doc;
      return Object.keys(d.cards).map(function (k) { return d.cards[k]; })
        .filter(function (c) { return !c.del && c.col === col; })
        .sort(function (a, b) { return (a.order || 0) - (b.order || 0); });
    },
    allCards: function () {
      var d = this.doc;
      return Object.keys(d.cards).map(function (k) { return d.cards[k]; }).filter(function (c) { return !c.del; });
    },
    setCard: function (id, patch) {
      var c = this.doc.cards[id];
      if (!c) return;
      this.doc.cards[id] = Object.assign({}, c, patch, { at: Date.now() });
      this.change();
    },
    addCard: function (col, fields, atTop) {
      var list = this.cardsIn(col).filter(function (c) { return !c.done; });
      var order = list.length ? (atTop ? list[0].order - 1000 : list[list.length - 1].order + 1000) : 1000;
      var c = Object.assign({ id: uid(), col: col, title: '', link: '', due: '', next: '', note: '', prio: 0, done: false, doneAt: 0, order: order }, fields, { at: Date.now() });
      this.doc.cards[c.id] = c;
      this.change();
      return c;
    },
    deleteCard: function (id) { this.setCard(id, { del: true }); },
    reorder: function (col, ids) {
      var now = Date.now(), self = this;
      ids.forEach(function (id, i) {
        var c = self.doc.cards[id];
        if (c && (c.col !== col || c.order !== (i + 1) * 1000)) self.doc.cards[id] = Object.assign({}, c, { col: col, order: (i + 1) * 1000, at: now });
      });
      this.change();
    },
    vibeList: function () {
      var v = this.doc.vibes || {};
      return Object.keys(v).map(function (k) { return v[k]; }).filter(function (x) { return !x.del; })
        .sort(function (a, b) { return (a.order || 0) - (b.order || 0); });
    },
    setFocus: function (id, patch) {
      this.doc.focus = this.doc.focus || {};
      this.doc.focus[id] = Object.assign({}, this.doc.focus[id] || { id: id }, patch, { at: Date.now() });
      this.change();
    },
    focusByDay: function () {
      var f = (this.doc && this.doc.focus) || {}, out = {};
      Object.keys(f).forEach(function (k) { var x = f[k]; if (!x.del && x.day) out[x.day] = (out[x.day] || 0) + (x.min || 0); });
      return out;
    },
    setVibe: function (id, patch) {
      this.doc.vibes = this.doc.vibes || {};
      var cur = this.doc.vibes[id] || { id: id, order: -Date.now() };
      this.doc.vibes[id] = Object.assign({}, cur, patch, { at: Date.now() });
      this.change();
      return this.doc.vibes[id];
    },
    // AI updates: your own marks on each tool (installed, hidden), keyed by the tool's id.
    aiState: function (id) { var a = (this.doc && this.doc.ai) || {}; return a[id] || null; },
    setAi: function (id, patch) {
      if (!this.doc.ai) this.doc.ai = {};
      var cur = this.doc.ai[id] || { id: id };
      this.doc.ai[id] = Object.assign({}, cur, patch, { at: Date.now() });
      this.change();
      return this.doc.ai[id];
    },
    // Research ideas, newest first.
    ideaList: function () {
      var v = (this.doc && this.doc.ideas) || {};
      return Object.keys(v).map(function (k) { return v[k]; }).filter(function (x) { return !x.del; })
        .sort(function (a, b) { return (b.created || 0) - (a.created || 0); });
    },
    setIdea: function (id, patch) {
      if (!this.doc.ideas) this.doc.ideas = {};
      var cur = this.doc.ideas[id] || { id: id, title: '', html: '', created: Date.now() };
      this.doc.ideas[id] = Object.assign({}, cur, patch, { at: Date.now() });
      this.change();
      return this.doc.ideas[id];
    },
    setColumns: function (cols) { this.doc.columns = cols; this.doc.columnsAt = Date.now(); this.change(); },
    setSettings: function (patch) { this.doc.settings = Object.assign({}, this.doc.settings, patch); this.doc.settingsAt = Date.now(); this.change(); }
  };

  /* ---------- unlock / lock ---------- */
  function getUnlock() {
    var u = lsGet(UNLOCK_KEY);
    if (!u || !u.token || !u.key || !(u.until > Date.now())) return null;
    return u;
  }

  var started = false, lockTimer = null;

  function start(u, preloaded) {
    Store.unlock = u;
    document.body.classList.remove('locked');
    var lockEl = $('#lockScreen');
    if (lockEl) lockEl.remove();
    var p;
    if (preloaded) {
      p = Promise.resolve(preloaded);
    } else {
      var cache = lsGet(CACHE_KEY);
      p = cache ? decrypt(cache.blob, u.key).then(function (doc) { return { doc: doc, rev: cache.rev, dirty: cache.dirty, cached: true }; })
        .catch(function () { return null; }) : Promise.resolve(null);
    }
    return p.then(function (first) {
      if (first) {
        Store.doc = first.doc; Store.rev = first.rev; Store.dirty = !!first.dirty;
        ready();
        if (first.cached) Store.refresh();
        return;
      }
      return fetchVault(u.token).then(function (row) {
        if (!row) { Launch.lock('Please unlock again.'); return; }
        return decrypt(row.blob, u.key).then(function (doc) { Store.doc = doc; Store.rev = row.rev; Store.dirty = false; Store.cacheLocal(); ready(); });
      });
    }).catch(function () {
      showFatal('Couldn’t load your launch pad. Check your connection and reload.');
    });
  }
  function ready() {
    if (started) { Store.emit('remote'); return; }
    started = true;
    if (Store.doc.settings && Store.doc.settings.background) applyBackground(Store.doc.settings.background, Store.doc.settings.backgroundUrl);
    Store.on(function (d, why) { if (why === 'remote' && d.settings && d.settings.background) applyBackground(d.settings.background, d.settings.backgroundUrl); Dock.refresh(); });
    Store.setStatus(Store.dirty ? 'saving' : 'saved');
    migrate();
    runPage(currentPage);
    setInterval(function () { Focus.tick(); }, 1000);
    Focus.tick();
    if (Store.dirty) Store.save();
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') { checkExpiry(); Store.refresh(); }
      else if (Store.dirty) Store.save();
    });
    window.addEventListener('online', function () { Store.save(); Store.refresh(); });
    setInterval(function () { if (document.visibilityState === 'visible') Store.refresh(); }, 120000);
    window.addEventListener('beforeunload', function (e) {
      if (Store.dirty) { Store.save(); e.preventDefault(); e.returnValue = ''; }
    });
    clearInterval(lockTimer);
    lockTimer = setInterval(checkExpiry, 30000);
    paintUnlockInfo();
  }
  // One-off updates to the saved launch pad (run once, on whichever device opens it first).
  function migrate() {
    var done = (Store.doc.settings && Store.doc.settings.migrations) || [], added = [];
    var titles = function () { var m = {}; Store.vibeList().forEach(function (v) { m[(v.title || '').toLowerCase()] = v; }); return m; };
    if (done.indexOf('vibes-2') === -1) {
      var byTitle = titles();
      var patch = function (title, fields) { var v = byTitle[title.toLowerCase()]; if (v) Store.setVibe(v.id, fields); };
      patch('Survey Studio', { image: '/assets/vibes/survey-studio.jpg' });
      patch('Grill My Supervisor', { image: '/assets/vibes/grill-my-supervisor.jpg', url: 'https://grillmysupervisor.online/', status: 'live', blurb: 'Where the Light Rests: a walkable 3D gallery of sandstone and glass. Kind words go on the posters, complaints in the bin.' });
      patch('Launch Pad', { image: '/assets/vibes/launch-pad.jpg', blurb: 'This daily workspace: focus music, agenda, calendar, tasks and vibecodings.' });
      if (!byTitle['tit for tat']) Store.setVibe(uid(), { title: 'Tit for Tat', url: 'https://ranranli.net/exhibition.html', date: '2026-10-02', status: 'video', image: '/assets/videos/tit-for-tat-poster.jpg', repo: '', blurb: 'Animated explainer: why the simplest strategy won the cooperation game.' });
      added.push('vibes-2');
    }
    if (done.indexOf('vibes-3') === -1) {
      // 12 Oct 2026: new Launch Pad preview (the glass task board) and the 4x4 cube tutorial.
      var t3 = titles();
      if (t3['launch pad']) Store.setVibe(t3['launch pad'].id, { image: '/assets/vibes/launch-pad.jpg?v=2' });
      if (!t3['solving the 4×4 cube']) Store.setVibe(uid(), { title: 'Solving the 4×4 Cube', url: 'https://claude.ai/artifact/Fy9ZZg7i14VTQcjhMg8h66', date: '2026-10-12', status: 'live', image: '/assets/vibes/solving-4x4.jpg', repo: '', blurb: 'Beginner’s guide to the 4×4: centers, edges, the 3×3 stage and parity, with a pastel 3D cube that plays every step.' });
      added.push('vibes-3');
    }
    if (done.indexOf('vibes-4') === -1) {
      // The 4x4 tutorial now lives on the site; move the card's link there unless it was edited by hand.
      var cube = titles()['solving the 4×4 cube'];
      if (cube && cube.url === 'https://claude.ai/artifact/Fy9ZZg7i14VTQcjhMg8h66') Store.setVibe(cube.id, { url: 'https://ranranli.net/magic-cube/' });
      added.push('vibes-4');
    }
    if (done.indexOf('vibes-5') === -1) {
      // 12 Oct 2026: fresh preview of the rebuilt Grill My Supervisor gallery.
      var gms = titles()['grill my supervisor'];
      if (gms) Store.setVibe(gms.id, { image: '/assets/vibes/grill-my-supervisor-2026-10-12.jpg' });
      added.push('vibes-5');
    }
    if (done.indexOf('vibes-6') === -1) {
      // 28 Oct 2026: the generative immersion journal atlas, the Berlin programme and generative-immersion.com
      // (skipped if a card with the same title or link is already there).
      var t6 = titles(), links = {};
      var linkKey = function (u) { return String(u || '').replace(/^https?:\/\/(www\.)?/i, '').replace(/\/+$/, '').toLowerCase(); };
      Store.vibeList().forEach(function (v) { if (v.url) links[linkKey(v.url)] = v; });
      [
        { title: 'Generative-immersion-journals', url: 'https://ranranli.net/generative-immersion-journals/', date: '2026-10-25', status: 'live', image: '/assets/generative-immersion-journals-preview.webp', repo: 'https://github.com/catherineranran/catherineranran.github.io/tree/main/generative-immersion-journals', blurb: 'Journal Atlas: 42 journals for research on generative immersion, compared by standing, impact factor, output, topic fit and the kinds of paper they take.' },
        { title: 'Ranran\u2019s Berlin Programme', url: 'https://claude.ai/artifact/X3mYLzuFLCR8A3ydLvoKhn', date: '2026-10-26', edited: '2026-10-26', status: 'live', image: '/assets/vibes/berlin-programme.webp', repo: '', blurb: 'Pocket programme for Falling Walls and Berlin Science Week, 6\u20139 November 2026: day tabs, a timeline coloured by venue, and alternatives to swap in.' },
        { title: 'Generative Immersion', url: 'https://generative-immersion.com/', date: '2026-10-25', status: 'live', image: '/assets/vibes/generative-immersion.jpg', repo: 'https://github.com/catherineranran/generative-immersion', blurb: 'Website of the Generative Immersion initiative with Botao Amber Hu: AI-generated immersive situations as research instruments for the behavioral sciences.' }
      ].forEach(function (v) {
        if (t6[v.title.toLowerCase()] || t6[v.title.replace('\u2019', "'").toLowerCase()] || links[linkKey(v.url)]) return;
        Store.setVibe(uid(), v);
      });
      added.push('vibes-6');
    }
    if (done.indexOf('vibes-7') === -1) {
      // 6 Dec 2026: vibecodings that weren't on the list yet (claude.ai artifacts, ranranli.net pages, GitHub repos).
      // Each card has a fixed id, so two devices running this at the same time add it once. A card is skipped when one
      // with the same title or link, or one of its other names, is already there, including one that was deleted.
      var seen = {}, all = Store.doc.vibes || {};
      var k7 = function (s) { return String(s || '').replace(/^https?:\/\/(www\.)?/i, '').replace(/\/+$/, '').replace(/’/g, "'").toLowerCase(); };
      Object.keys(all).forEach(function (id) { [all[id].title, all[id].url].forEach(function (s) { if (k7(s)) seen[k7(s)] = true; }); });
      var site = 'https://github.com/catherineranran/catherineranran.github.io/tree/main/';
      [
        { id: 'v7-pleasure-island', also: ['Pleasure Island'], title: 'The Pleasure Island Experiment', url: 'https://ranranli.net/pleasure-island-experiment/', date: '2026-10-05', status: 'live', image: '/assets/pleasure-island-preview.jpg', repo: site + 'pleasure-island-experiment', blurb: 'Hedonism or sustainability? Spend one season on a fragile island, from 2026 to 2051, and see what your choices leave of it. A browser prototype of a VR study.' },
        { id: 'v7-vibe-shepherding', also: ['Herding Alpacas on the Ili Grassland'], title: 'Vibe-shepherding', url: 'https://ranranli.net/vibe-shepherding/', date: '2026-10-05', status: 'live', image: '/assets/vibe-shepherding-preview.jpg', repo: 'https://github.com/catherineranran/vibe-shepherding', blurb: 'Herding Alpacas on the Ili Grassland: walk an endless river valley in first person while a flock of alpacas follows you. A three.js clone of hyraland/shepherd.' },
        { id: 'v7-van-gogh-worlds', title: 'Van Gogh Worlds', url: 'https://claude.ai/artifact/9iSkFXEYBNQ48kYmSMxymy', date: '2026-10-02', status: 'live', image: '/assets/vibes/van-gogh-worlds.webp', repo: '', blurb: 'Walk into eight of Van Gogh’s paintings, from The Starry Night to Wheatfield with Crows: each one becomes a 3D world made of brushstrokes. In English and Chinese, and in VR headsets.' },
        { id: 'v7-irises', title: 'Irises', url: 'https://claude.ai/artifact/XKAdkKcv4VmFqg3gPigUU6', date: '2026-10-03', status: 'live', image: '/assets/vibes/irises.webp', repo: '', blurb: 'Van Gogh’s Irises, painted in his manner and rebuilt as a field you can walk: the wind moves the leaves, the sun turns slowly and butterflies cross the path.' },
        { id: 'v7-exhibition', also: ['Exhibition | Ranran Li', 'Exhibition Preview', 'A Personal Exhibition of Rants Surviving—and Enjoying—Academia'], nameOnly: true, title: 'Exhibition', url: 'https://ranranli.net/exhibition.html', date: '2026-10-02', status: 'live', image: '/assets/vibes/exhibition.webp', repo: site + 'exhibition.html', blurb: 'A Personal Exhibition of Rants Surviving—and Enjoying—Academia: side-scrolling columns of daily rants, the Vibecoding everyday feed and ideas from the file drawer.' },
        { id: 'v7-liquid-glass', title: 'Ranran Li Liquid Glass', url: 'https://claude.ai/artifact/PJqrfrM5c3LnLsttYp9vd9', date: '2026-10-12', status: 'preview', image: '/assets/vibes/ranranli-liquid-glass.webp', repo: '', blurb: 'Her homepage redesigned in liquid glass: frosted panels and a floating pill navigation over the starry sky. A full-page design preview; the live site kept the glass for the navigation, contact and footer.' },
        { id: 'v7-crim-journals', also: ['Psych-Criminology Journal Atlas', 'Criminology Journal Atlas'], title: 'Criminology-journals', url: 'https://ranranli.net/crim-journals/', date: '2026-10-23', status: 'live', image: '/assets/crim-journals-preview.webp', repo: site + 'crim-journals', blurb: 'Journal Atlas: 32 criminology and psychology-and-law journals, compared by standing, impact factor, output, article policy and fit for psychological research.' },
        { id: 'v7-vr-journals', also: ['VR Journal Atlas'], title: 'VR-journals', url: 'https://ranranli.net/VR-journals/', date: '2026-10-23', status: 'live', image: '/assets/vr-journals-preview.webp', repo: site + 'VR-journals', blurb: 'Journal Atlas: 30 journals that publish virtual reality research in the behavioral sciences, compared by standing, impact factor, output, article policy and how often they take VR work.' },
        { id: 'v7-personality-journals', also: ['Personality Journal Atlas'], title: 'Personality-journals', url: 'https://ranranli.net/personality-journals/', date: '2026-10-23', status: 'live', image: '/assets/personality-journals-preview.webp', repo: site + 'personality-journals', blurb: 'Journal Atlas: 30 journals for personality and individual-differences research, compared by standing, impact factor, output, article policy and how central personality is to each.' },
        { id: 'v7-psych101', title: 'Psych101', url: 'https://ranranli.net/psych101/', date: '2026-11-05', status: 'live', image: '/assets/psych101-preview.webp', repo: site + 'psych101', blurb: 'A gentle, illustrated intro to psychology for kids in China, where science meets spirituality: personality, situations and the connections between people. In Chinese and English (见自己 · 见天地 · 见众生).' },
        { id: 'v7-slides-gallery', also: ['https://ranranli.net/slides-gallary/'], title: 'Slides Gallery', url: 'https://ranranli.net/slides-gallery/', date: '2026-10-18', status: 'live', image: '/assets/vibes/slides-gallery.jpg', repo: site + 'slides-gallery', blurb: 'Six presentation looks for research talks (Liquid Glass, Manuscript, Dark Lab, Riso, Committee, Ink & Paper) and the Berlin Science Week 2026 template: present them in the browser or download them for PowerPoint.' },
        { id: 'v7-dr-tiffany', also: ['Dr. Tiffany', 'Tiffany'], title: 'Cheers to (to be) Dr. Tiffany', url: 'https://tiffany-dr-to-be.com/', date: '2026-07-06', status: 'live', image: '/assets/vibes/dr-tiffany.webp', repo: 'https://github.com/catherineranran/Tiffany', blurb: 'A PhD celebration page for a friend: friends and colleagues leave congratulations and photos on a shared message wall.' }
      ].forEach(function (v) {
        // The Exhibition card shares its link with Tit for Tat (the video lives on that page), so only names count for it.
        var names = [v.title].concat(v.also || [], v.nameOnly ? [] : [v.url]);
        if (all[v.id] || names.some(function (s) { return seen[k7(s)]; })) return;
        var card = {};
        ['title', 'url', 'date', 'status', 'image', 'repo', 'blurb'].forEach(function (f) { card[f] = v[f]; });
        Store.setVibe(v.id, card);
      });
      added.push('vibes-7');
    }
    if (added.length) Store.setSettings({ migrations: done.concat(added) });
  }

  function checkExpiry() {
    if (Store.unlock && !getUnlock()) {
      if (Store.dirty) Store.save().then(function () { Launch.lock('Unlocked for 8 hours — time’s up. Enter your password to continue.'); });
      else Launch.lock('Unlocked for 8 hours — time’s up. Enter your password to continue.');
    }
  }
  function paintUnlockInfo() {
    var n = $('#unlockInfo'), u = lsGet(UNLOCK_KEY);
    if (!n || !u) return;
    var d = new Date(u.until);
    n.textContent = 'Unlocked until ' + d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
    fitTop();
  }
  function showFatal(msg) {
    var main = $('main');
    if (main) main.innerHTML = '<div class="fatal">' + esc(msg) + '</div>';
  }

  function showLock(message) {
    document.body.classList.add('locked');
    if ($('#lockScreen')) return;
    var wrap = el('div', { id: 'lockScreen', class: 'lock' });
    wrap.innerHTML =
      '<form class="lock-card" autocomplete="off">' +
      '  <div class="lock-sun" aria-hidden="true"></div>' +
      '  <p class="lock-date">' + esc(new Date().toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })) + '</p>' +
      '  <h1>Good to see you, Ranran</h1>' +
      '  <p class="lock-sub">' + esc(message || 'Enter your password to open today’s launch pad.') + '</p>' +
      '  <label class="sr" for="lockPw">Password</label>' +
      '  <input id="lockPw" type="password" placeholder="Password" autocomplete="current-password" required autofocus>' +
      '  <button type="submit" class="btn primary">Unlock for 8 hours</button>' +
      '  <p class="lock-status" role="status" aria-live="polite"></p>' +
      '</form>';
    document.body.appendChild(wrap);
    var form = $('form', wrap), pw = $('#lockPw', wrap), status = $('.lock-status', wrap), btn = $('button', wrap);
    setTimeout(function () { pw.focus(); }, 50);
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!pw.value) return;
      btn.disabled = true; status.className = 'lock-status'; status.textContent = 'Checking…';
      var d;
      derive(pw.value).then(function (r) {
        d = r;
        return fetchVault(d.token);
      }).then(function (row) {
        if (!row) {
          btn.disabled = false; status.className = 'lock-status bad'; status.textContent = 'That’s not the password.';
          pw.select();
          return;
        }
        return decrypt(row.blob, d.key).then(function (doc) {
          var u = { token: d.token, key: d.key, until: Date.now() + (CFG.unlockHours || 8) * 3600000 };
          lsSet(UNLOCK_KEY, u);
          var cache = lsGet(CACHE_KEY);
          var pre = { doc: doc, rev: row.rev, dirty: false };
          // Changes made offline on this device before the lock are merged back in.
          var p = cache && cache.dirty ? decrypt(cache.blob, d.key).then(function (local) { pre.doc = mergeDocs(local, doc); pre.dirty = true; }).catch(function () {}) : Promise.resolve();
          return p.then(function () { return start(u, pre); });
        });
      }).catch(function () {
        btn.disabled = false; status.className = 'lock-status bad'; status.textContent = 'Couldn’t reach the server. Check your connection.';
      });
    });
  }

  /* ---------- page shell ---------- */
  function shell(active) {
    var top = el('header', { class: 'top' });
    top.innerHTML =
      '<div class="top-date">' +
      '  <p class="eyebrow" id="topGreeting"></p>' +
      '  <h1 id="topDay"></h1>' +
      '  <p class="top-sub"><span id="topDate"></span><span class="dot">·</span><span id="topWeek"></span><span class="dot">·</span><span id="topTime"></span></p>' +
      '</div>' +
      '<nav class="tabs" aria-label="Launch pad">' +
      '  <a href="/launch/" data-page="home" class="tab' + (active === 'home' ? ' on' : '') + '">Today</a>' +
      '  <a href="/launch/calendar/" data-page="calendar" class="tab' + (active === 'calendar' ? ' on' : '') + '">Calendar</a>' +
      '  <a href="/launch/task-list/" data-page="tasks" class="tab' + (active === 'tasks' ? ' on' : '') + '">Tasks</a>' +
      '  <a href="/launch/reading/" data-page="reading" class="tab' + (active === 'reading' ? ' on' : '') + '">Reading</a>' +
      '  <a href="/launch/research-ideas/" data-page="ideas" class="tab' + (active === 'ideas' ? ' on' : '') + '">Ideas</a>' +
      '  <a href="/launch/positions/" data-page="positions" class="tab' + (active === 'positions' ? ' on' : '') + '">Positions</a>' +
      '  <a href="/launch/vibecodings/" data-page="vibes" class="tab' + (active === 'vibes' ? ' on' : '') + '">Vibecodings</a>' +
      '  <a href="/launch/AI-updates/" data-page="ai" class="tab' + (active === 'ai' ? ' on' : '') + '">AI<span class="tab-long"> updates</span></a>' +
      '</nav>' +
      '<div class="top-tools">' +
      '  <a class="btn small site-link" href="https://ranranli.net/" target="_blank" rel="noopener">To Personal Site ' + ICONS.ext + '</a>' +
      '  <a id="focusPill" class="focus-pill" href="/launch/" hidden title="Focus timer running"><i></i><b></b></a>' +
      '  <span id="syncStatus" class="sync"></span>' +
      '  <span id="unlockInfo" class="unlock-info"></span>' +
      '  <button type="button" class="icon-btn" id="bgBtn" title="Change background" aria-label="Change background">' + ICONS.image + '</button>' +
      '  <button type="button" class="icon-btn" id="settingsBtn" title="Settings" aria-label="Settings">' + ICONS.gear + '</button>' +
      '  <button type="button" class="icon-btn" id="lockBtn" title="Lock now" aria-label="Lock now">' + ICONS.lock + '</button>' +
      '</div>';
    document.body.insertBefore(top, document.body.firstChild);
    function tick() {
      var d = new Date(), h = d.getHours();
      $('#topGreeting').textContent = h < 5 ? 'Late night, Ranran' : h < 12 ? 'Good morning, Ranran' : h < 18 ? 'Good afternoon, Ranran' : 'Good evening, Ranran';
      $('#topDay').textContent = d.toLocaleDateString('en-GB', { weekday: 'long' });
      $('#topDate').textContent = d.toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
      $('#topWeek').textContent = 'Week ' + isoWeek(d);
      $('#topTime').textContent = d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
    }
    tick(); setInterval(function () { tick(); fitTop(); }, 15000);
    fitTop();
    window.addEventListener('resize', fitTop);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitTop);
    $('#lockBtn').addEventListener('click', function () {
      var go = function () { Launch.lock(); };
      if (Store.dirty) Store.save().then(go); else go();
    });
    $('#settingsBtn').addEventListener('click', openSettings);
    $('#bgBtn').addEventListener('click', openBackgrounds);
  }

  // The header keeps one row while the date, the tabs and the tools fit side by side; otherwise the
  // tabs move under the date (.top.stack). Below 900px the CSS always stacks them.
  var topStacked = false;
  function fitTop() {
    var top = $('header.top'), tabs = top && $('.tabs', top), tools = top && $('.top-tools', top), day = top && $('#topDay', top);
    if (!tabs || !tools || !day) return;
    if (window.innerWidth <= 900) { topStacked = false; top.classList.remove('stack'); return; }
    var cs = getComputedStyle(top), gap = parseFloat(cs.columnGap) || 16, toolsW = 0, shown = 0;
    Array.prototype.forEach.call(tools.children, function (c) {
      if (c.offsetParent === null) return;
      toolsW += c.getBoundingClientRect().width; shown++;
    });
    toolsW += Math.max(0, shown - 1) * (parseFloat(getComputedStyle(tools).columnGap) || 4);
    var r = document.createRange(); r.selectNodeContents(day);
    var need = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) + Math.max(r.getBoundingClientRect().width, 150) + tabs.scrollWidth + toolsW + 2 * gap;
    topStacked = need > top.clientWidth - (topStacked ? 24 : 0);   // a little slack before going back to one row
    top.classList.toggle('stack', topStacked);
  }

  function openSettings() {
    if (!Store.doc) return;
    var s = Store.doc.settings || {};
    var dlg = el('dialog', { class: 'modal' });
    dlg.innerHTML =
      '<form method="dialog" class="modal-body">' +
      '  <h2>Settings</h2>' +
      '  <label>Focus music link <small>Your Brain.fm player link.</small><input name="music" placeholder="https://my.brain.fm/…"></label>' +
      '  <label>Second time zone in the calendar <small>Shown next to your own, like in Google Calendar. Leave empty for none.</small><input name="tz2" placeholder="Asia/Shanghai"></label>' +
      '  <label>Short name for it <input name="tz2label" placeholder="CN"></label>' +
      '  <label>Reading notes doc <small>The Google Doc shown in the Reading tab (sharing: anyone with the link).</small><input name="readingDoc" placeholder="https://docs.google.com/document/d/…"></label>' +
      '  <label>Positions sheet <small>The Google Sheet shown in the Positions tab (sharing: anyone with the link).</small><input name="positionsSheet" placeholder="https://docs.google.com/spreadsheets/d/…"></label>' +
      '  <div class="modal-actions"><span class="left"><button type="button" class="btn ghost" data-bg>Change background…</button><button type="button" class="btn ghost" data-pw>Change password…</button></span><button value="cancel" class="btn">Cancel</button><button value="save" class="btn primary">Save</button></div>' +
      '</form>';
    document.body.appendChild(dlg);
    var f = $('form', dlg);
    f.music.value = s.musicUrl || '';
    f.tz2.value = s.tz2 == null ? 'Asia/Shanghai' : s.tz2;
    f.tz2label.value = s.tz2label == null ? 'CN' : s.tz2label;
    f.readingDoc.value = s.readingDoc || '';
    f.positionsSheet.value = s.positionsSheet || '';
    $('[data-bg]', dlg).addEventListener('click', function () { dlg.close(); openBackgrounds(); });
    $('[data-pw]', dlg).addEventListener('click', function () { dlg.close(); openPassword(); });
    dlg.addEventListener('close', function () {
      if (dlg.returnValue === 'save') {
        var tz2 = f.tz2.value.trim();
        if (tz2) { try { new Intl.DateTimeFormat('en-GB', { timeZone: tz2 }); } catch (e) { tz2 = ''; } }
        Store.setSettings({ musicUrl: f.music.value.trim(), tz2: tz2, tz2label: f.tz2label.value.trim(), readingDoc: f.readingDoc.value.trim(), positionsSheet: f.positionsSheet.value.trim() });
      }
      dlg.remove();
    });
    dlg.showModal();
  }

  /* ---------- change password ---------- */
  function openPassword() {
    var dlg = el('dialog', { class: 'modal' });
    dlg.innerHTML =
      '<form method="dialog" class="modal-body" autocomplete="off">' +
      '  <h2>Change password</h2>' +
      '  <p class="muted small-note">Your tasks and settings get re-locked with the new password. Other devices will ask for it the next time they sync.</p>' +
      '  <label>New password <input type="password" name="p1" autocomplete="new-password" required minlength="6"></label>' +
      '  <label>Repeat it <input type="password" name="p2" autocomplete="new-password" required minlength="6"></label>' +
      '  <p class="muted small-note err" role="status"></p>' +
      '  <div class="modal-actions"><button value="cancel" class="btn" formnovalidate>Cancel</button><button value="ok" class="btn primary">Change password</button></div>' +
      '</form>';
    document.body.appendChild(dlg);
    var f = $('form', dlg), err = $('.err', dlg);
    f.addEventListener('submit', function (e) {
      if (!e.submitter || e.submitter.value !== 'ok') return;
      e.preventDefault();
      if (f.p1.value !== f.p2.value) { err.textContent = 'The two don’t match.'; return; }
      if (f.p1.value.length < 6) { err.textContent = 'Use at least 6 characters.'; return; }
      err.textContent = 'Re-locking your data…';
      var go = Store.dirty ? Store.save() : Promise.resolve();
      var nd;
      go.then(function () { return derive(f.p1.value); }).then(function (d) {
        nd = d;
        return Promise.all([encrypt(Store.doc, d.key), crypto.subtle.digest('SHA-256', te.encode(d.token))]);
      }).then(function (r) {
        return rpc('launch_rekey', { p_id: CFG.vaultId, p_token: Store.unlock.token, p_new_hash: hex(r[1]), p_blob: r[0], p_rev: Store.rev });
      }).then(function (rev) {
        var u = { token: nd.token, key: nd.key, until: (lsGet(UNLOCK_KEY) || {}).until || Date.now() + 8 * 3600000 };
        lsSet(UNLOCK_KEY, u);
        Store.unlock = u; Store.rev = rev; Store.dirty = false;
        Store.cacheLocal();
        err.textContent = 'Done. Use the new password from now on.';
        setTimeout(function () { dlg.close(); }, 1200);
      }).catch(function (x) {
        err.textContent = 'Couldn’t change it (' + (x && x.message || 'error') + '). Your old password still works.';
      });
    });
    dlg.addEventListener('close', function () { dlg.remove(); });
    dlg.showModal();
  }

  /* ---------- backgrounds ---------- */
  var U = 'https://images.unsplash.com/';
  var BACKGROUNDS = [
    { id: 'pink-range', name: 'Pink alpine range', photo: 'photo-1705873339772-605ce4d98e99' },
    { id: 'pink-snow', name: 'Snowy ridge at dusk', photo: 'photo-1549472579-e133f59d8b23' },
    { id: 'golden-peak', name: 'Golden peak', photo: 'photo-1603989112393-db862d0176b4' },
    { id: 'pastel-range', name: 'Pastel range', photo: 'photo-1582045741356-d2dae798716c' },
    { id: 'cloud-island', name: 'Peak above the clouds', photo: 'photo-1486046866764-e426b5b93d98' },
    { id: 'rose-ridge', name: 'Rose-lit ridge', photo: 'photo-1501082183835-b7b33db89c3f' },
    { id: 'pastel-peaks', name: 'Pastel peaks (illustrated)', url: '/launch/assets/bg/pastel-peaks.svg' },
    { id: 'alpine-dusk', name: 'Alpine dusk', photo: 'photo-1508020268086-b96cf4f4bb2e' },
    { id: 'blue-sky', name: 'Blue sky', photo: 'photo-1602498456745-e9503b30470b' },
    { id: 'soft-clouds', name: 'Soft clouds', photo: 'photo-1514477917009-389c76a86b68' },
    { id: 'ocean-day', name: 'Ocean day', photo: 'photo-1501589345162-ecc3f6fc298b' },
    { id: 'alpine-meadow', name: 'Alpine meadow', photo: 'photo-1615117804087-6629d6f20e80' },
    { id: 'clear-sky', name: 'Clear sky', css: 'radial-gradient(70% 50% at 75% 15%, rgba(255,255,255,.75) 0%, transparent 70%), linear-gradient(180deg, #2f7fd0 0%, #5aa9e6 45%, #a9d6f5 80%, #e8f4fd 100%)' },
    { id: 'mirror-sky', name: 'Mirror sky', photo: 'photo-1746185896983-5e021159cb04' },
    { id: 'lilac-fjord', name: 'Lilac fjord', photo: 'photo-1749230322510-8257ea537970' },
    { id: 'evening-sea', name: 'Evening sea', photo: 'photo-1708819250631-bb426d85c3a7' },
    { id: 'white-sands', name: 'White sands moon', photo: 'photo-1554147090-e1221a04a025' },
    { id: 'lavender-peaks', name: 'Lavender peaks', photo: 'photo-1517504734587-2890819debab' },
    { id: 'ranranli', name: 'ranranli.net', css: '#2D3748', particles: true }
  ];

  var BG_KEY = 'launch.bg.v1';
  function bgCss(b, w) {
    if (!b) b = BACKGROUNDS[0];
    if (b.css) return b.css;
    var url = b.url || (U + b.photo + '?auto=format&fit=crop&w=' + (w || 2400) + '&q=80');
    return 'url("' + url.replace(/"/g, '%22') + '")';
  }
  function findBg(id, custom) {
    if (id === 'custom' && custom) return { id: 'custom', url: custom };
    for (var i = 0; i < BACKGROUNDS.length; i++) if (BACKGROUNDS[i].id === id) return BACKGROUNDS[i];
    return BACKGROUNDS[0];
  }
  function applyBackground(id, custom) {
    var layer = document.getElementById('bgLayer');
    if (!layer) {
      layer = el('div', { id: 'bgLayer', 'aria-hidden': 'true' });
      document.body.insertBefore(layer, document.body.firstChild);
    }
    var b = findBg(id, custom);
    layer.style.backgroundImage = b.particles ? 'none' : bgCss(b);
    layer.style.backgroundColor = b.particles ? b.css : '';
    layer.classList.toggle('plain', !!b.particles);
    particles(!!b.particles);
    lsSet(BG_KEY, { id: b.id, custom: b.url || '' });
  }
  (function () { var c = lsGet(BG_KEY) || {}; applyBackground(c.id, c.custom); })();

  // The same drifting shapes as the main site (particles.js with the site's settings).
  var particlesLoad = null;
  function particles(on) {
    var host = document.getElementById('bgParticles');
    if (!on) { if (host) host.remove(); return; }
    if (host) return;
    host = el('div', { id: 'bgParticles', 'aria-hidden': 'true' });
    document.body.insertBefore(host, document.body.firstChild);
    particlesLoad = particlesLoad || new Promise(function (res, rej) {
      if (window.particlesJS) return res();
      var sc = document.createElement('script');
      sc.src = 'https://cdn.jsdelivr.net/particles.js/2.0.0/particles.min.js'; sc.onload = res; sc.onerror = rej;
      document.head.appendChild(sc);
    });
    particlesLoad.then(function () {
      if (!document.getElementById('bgParticles')) return;
      window.particlesJS('bgParticles', {
        particles: {
          number: { value: 80, density: { enable: true, value_area: 800 } },
          color: { value: ['#ffffff', '#30b659', '#111827'] },
          shape: { type: ['circle', 'triangle', 'square'], stroke: { width: 0 }, polygon: { nb_sides: 4 } },
          opacity: { value: 0.5, random: false },
          size: { value: 8, random: true },
          line_linked: { enable: true, distance: 150, color: '#ffffff', opacity: 0.4, width: 1 },
          move: { enable: true, speed: 0.8, direction: 'none', random: false, straight: false, out_mode: 'out', bounce: false }
        },
        interactivity: { detect_on: 'window', events: { onhover: { enable: false }, onclick: { enable: false }, resize: true } },
        retina_detect: true
      });
    }).catch(function () { /* offline: plain colour */ });
  }

  function openBackgrounds() {
    var s = (Store.doc && Store.doc.settings) || {}, cur = lsGet(BG_KEY) || {};
    var dlg = el('dialog', { class: 'modal wide' });
    dlg.innerHTML =
      '<form method="dialog" class="modal-body">' +
      '  <h2>Background</h2>' +
      '  <div class="bg-grid">' + BACKGROUNDS.map(function (b) {
        var look = b.particles ? 'background:radial-gradient(circle at 20% 30%, #30b659 0 5px, transparent 6px), radial-gradient(circle at 70% 60%, #fff 0 4px, transparent 5px), radial-gradient(circle at 45% 80%, #111827 0 6px, transparent 7px), radial-gradient(circle at 85% 20%, #fff 0 3px, transparent 4px), #2D3748' : 'background-image:' + bgCss(b, 480);
        return '<button type="button" class="bg-opt' + ((cur.id || BACKGROUNDS[0].id) === b.id ? ' on' : '') + '" data-id="' + b.id + '" style="' + esc(look) + '"><span>' + esc(b.name) + '</span></button>';
      }).join('') + '</div>' +
      '  <label>Or your own image link <input name="custom" placeholder="https://…jpg"></label>' +
      '  <p class="muted small-note">Photos from <a href="https://unsplash.com" target="_blank" rel="noopener">Unsplash</a>, free to use.</p>' +
      '  <div class="modal-actions"><button value="close" class="btn primary">Done</button></div>' +
      '</form>';
    document.body.appendChild(dlg);
    var f = $('form', dlg);
    f.custom.value = cur.id === 'custom' ? cur.custom : '';
    function pick(id, custom) {
      applyBackground(id, custom);
      dlg.querySelectorAll('.bg-opt').forEach(function (n) { n.classList.toggle('on', n.dataset.id === id); });
      if (Store.doc) Store.setSettings({ background: id, backgroundUrl: custom || '' });
    }
    dlg.addEventListener('click', function (e) { var o = e.target.closest('.bg-opt'); if (o) pick(o.dataset.id); });
    f.custom.addEventListener('change', function () { var u = safeUrl(f.custom.value); if (u) pick('custom', u); });
    dlg.addEventListener('close', function () { dlg.remove(); });
    dlg.showModal();
  }

  var ICONS = {
    gear: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
    lock: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
    image: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-9 9"/></svg>',
    ext: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/></svg>'
  };

  /* ---------- page lifecycle: switch tabs inside one page ---------- */
  var pageScope = [], pages = {}, currentPage = null, shellBuilt = false, navSeq = 0;
  function scoped(off) { pageScope.push(off); }
  function cleanupPage() { var list = pageScope; pageScope = []; list.forEach(function (f) { try { f(); } catch (e) { /* ignore */ } }); }
  var SCRIPT_PAGE = { 'home.js': 'home', 'calendar.js': 'calendar', 'board.js': 'tasks', 'vibes.js': 'vibes', 'reading.js': 'reading', 'ai.js': 'ai', 'positions.js': 'positions', 'ideas.js': 'ideas' };
  var loadedScripts = {};
  Array.prototype.forEach.call(document.querySelectorAll('script[src]'), function (s) { loadedScripts[s.getAttribute('src').split('?')[0]] = true; });
  function runPage(name) {
    currentPage = name;
    document.querySelectorAll('.tabs .tab').forEach(function (t) { t.classList.toggle('on', t.dataset.page === name); });
    if (pages[name]) pages[name](Store.doc);
    Dock.place();
    paintPill();
  }
  function go(url, push) {
    var u = new URL(url, location.href), my = ++navSeq;
    return fetch(u.pathname, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error('nav'); return r.text(); }).then(function (html) {
      if (my !== navSeq) return;
      var d = new DOMParser().parseFromString(html, 'text/html'), main = d.querySelector('main');
      if (!main) throw new Error('nav');
      var srcs = Array.prototype.map.call(d.querySelectorAll('script[src]'), function (x) { return x.getAttribute('src'); });
      var name = null;
      srcs.forEach(function (src) { var f = src.split('?')[0].split('/').pop(); if (SCRIPT_PAGE[f]) name = SCRIPT_PAGE[f]; });
      if (!name) throw new Error('nav');
      cleanupPage();
      document.querySelectorAll('dialog[open]').forEach(function (x) { x.close(); });
      document.querySelectorAll('.menu').forEach(function (x) { x.remove(); });
      if (push !== false) history.pushState({}, '', u.pathname + u.search + u.hash);
      document.title = d.title;
      document.querySelector('main').innerHTML = main.innerHTML;
      window.scrollTo(0, 0);
      var chain = Promise.resolve();
      srcs.forEach(function (src) {
        var key = src.split('?')[0];
        if (loadedScripts[key]) return;
        loadedScripts[key] = true;
        chain = chain.then(function () {
          return new Promise(function (res, rej) { var sc = document.createElement('script'); sc.src = src; sc.onload = res; sc.onerror = rej; document.body.appendChild(sc); });
        });
      });
      return chain.then(function () { runPage(name); });
    }).catch(function () { location.href = u.href; });
  }
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || !started) return;
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.target === '_blank' || a.hasAttribute('download')) return;
    var u = new URL(a.href, location.href);
    if (u.origin !== location.origin || !/^\/launch\//.test(u.pathname)) return;
    if (u.pathname === location.pathname && u.hash) return;
    e.preventDefault();
    go(u.href);
  });
  window.addEventListener('popstate', function () { if (started) go(location.href, false); });

  /* ---------- focus music: one Brain.fm player that survives tab switches ---------- */
  var Dock = {
    el: null, frame: null, open: false, ro: null,
    url: function () { return safeUrl(((Store.doc && Store.doc.settings) || {}).musicUrl || 'https://my.brain.fm/'); },
    ensure: function () {
      if (this.el) return;
      var self = this;
      this.el = el('div', { id: 'musicDock', class: 'music-dock' });
      this.el.innerHTML = '<div class="dock-bar"><button type="button" class="dock-toggle" aria-expanded="false"><i></i>Focus music</button>' +
        '<a class="icon-btn" href="/launch/" title="Back to Today" aria-label="Back to Today">⤢</a>' +
        '<button type="button" class="icon-btn dock-close" title="Stop the music" aria-label="Stop the music">✕</button></div>';
      this.frame = el('iframe', { title: 'Brain.fm', src: this.url(), allow: 'autoplay; encrypted-media; fullscreen; picture-in-picture' });
      this.el.appendChild(this.frame);
      document.body.appendChild(this.el);
      this.el.querySelector('.dock-toggle').addEventListener('click', function () { self.open = !self.open; self.place(); });
      this.el.querySelector('.dock-close').addEventListener('click', function () { self.stop(); });
      if (!this.resizing) { this.resizing = true; window.addEventListener('resize', function () { self.place(); }); }
    },
    // Remove the in-page player (its music stops).
    stop: function () {
      if (this.ro) { this.ro.disconnect(); this.ro = null; }
      if (this.el) this.el.remove();
      this.el = null; this.frame = null;
    },
    place: function () {
      var slot = document.getElementById('musicSlot'), self = this;
      if (MusicWin.open()) { this.stop(); return; }   // the music plays in its own window instead
      if (this.ro) { this.ro.disconnect(); this.ro = null; }
      if (slot) {
        this.ensure();
        this.el.className = 'music-dock docked';
        var sync = function () {
          if (!self.el || !document.body.contains(slot)) return;
          var r = slot.getBoundingClientRect();
          self.el.style.left = (r.left + window.scrollX) + 'px'; self.el.style.top = (r.top + window.scrollY) + 'px';
          self.el.style.width = r.width + 'px'; self.el.style.height = r.height + 'px';
        };
        sync();
        this.ro = new ResizeObserver(sync); this.ro.observe(slot); this.ro.observe(document.body);
      } else if (this.el) {
        this.el.className = 'music-dock mini' + (this.open ? ' open' : '');
        this.el.style.left = this.el.style.top = this.el.style.width = this.el.style.height = '';
        this.el.querySelector('.dock-toggle').setAttribute('aria-expanded', String(this.open));
      }
    },
    refresh: function () {
      if (this.frame && this.frame.getAttribute('src') !== this.url()) this.frame.src = this.url();
      MusicWin.setUrl(this.url());
    }
  };

  /* ---------- the music in its own small window ----------
     A page reload always stops music that plays inside the page. In its own window (/launch/music/)
     Brain.fm keeps playing, and keeps its timer, however often the launch pad is refreshed. That
     window says it's alive every 2 s through localStorage; while it is, the in-page player stays off. */
  var MUSIC_ALIVE = 'launch.music.alive', MUSIC_CMD = 'launch.music.cmd', MUSIC_WIN = 'ranran-music';
  var MusicWin = {
    listeners: [], was: null,
    // The window clears its sign when it closes; the long grace only matters if it crashed (a paused,
    // minimised window may only be woken once a minute by the browser).
    open: function () { var a = lsGet(MUSIC_ALIVE); return !!(a && Date.now() - a.at < 75000); },
    on: function (fn) { var l = this.listeners; l.push(fn); return function () { var i = l.indexOf(fn); if (i !== -1) l.splice(i, 1); }; },
    check: function () {
      if (!started) return;   // nothing to place before the launch pad is unlocked
      var now = this.open();
      if (now === this.was) return;
      this.was = now;
      Dock.place();
      this.listeners.forEach(function (fn) { fn(now); });
    },
    page: function (url) { return '/launch/music/#u=' + encodeURIComponent(url); },
    // Opens the music window, or brings it to the front if it is already open. Call it from a click.
    show: function () {
      var url = Dock.url(), already = this.open();
      var w = Math.min(440, screen.availWidth), h = Math.min(760, screen.availHeight);
      var feat = 'popup=yes,width=' + w + ',height=' + h + ',left=' + ((screen.availLeft || 0) + screen.availWidth - w) + ',top=' + (screen.availTop || 0);
      var win = window.open('', MUSIC_WIN, feat);
      if (!win) { window.open(this.page(url), '_blank'); }
      else {
        var blank = false; try { blank = win.location.href === 'about:blank'; } catch (e) { /* not ours */ }
        if (blank && already) { win.close(); }              // it's open from another tab: leave that one playing
        else if (blank) win.location.replace(this.page(url));
        else try { win.focus(); } catch (e) { /* ignore */ }
      }
      lsSet(MUSIC_ALIVE, { at: Date.now(), url: url });   // counts as open straight away
      this.was = null; this.check();
    },
    close: function () { lsSet(MUSIC_CMD, { type: 'close', at: Date.now() }); lsDel(MUSIC_ALIVE); this.was = null; this.check(); },
    setUrl: function (url) { if (this.open()) lsSet(MUSIC_CMD, { type: 'url', url: url, at: Date.now() }); }
  };
  window.addEventListener('storage', function (e) { if (e.key === MUSIC_ALIVE) MusicWin.check(); });
  setInterval(function () { MusicWin.check(); }, 2500);

  /* ---------- focus timer + concentration log (runs on every tab) ---------- */
  var FOCUS_KEY = 'launch.focus.v1';
  var Focus = {
    listeners: [],
    on: function (fn) { var l = this.listeners; l.push(fn); return function () { var i = l.indexOf(fn); if (i !== -1) l.splice(i, 1); }; },
    emit: function () { this.listeners.forEach(function (fn) { fn(); }); paintPill(); },
    state: function () { var t = lsGet(FOCUS_KEY) || {}; if (!t.mins) t.mins = 50; return t; },
    save: function (t) { lsSet(FOCUS_KEY, t); this.emit(); },
    running: function () { return !!this.state().endAt; },
    left: function () { var t = this.state(); return t.endAt ? Math.max(0, t.endAt - Date.now()) : (t.left != null ? t.left : t.mins * 60000); },
    // Every running stretch is saved as a session { day, start, min }, updated each minute,
    // so the day's total grows live and nothing is lost if the page closes.
    log: function (t, end) {
      if (!t.seg || !Store.doc || !Store.unlock) return;
      var min = Math.round(Math.max(0, (end || Date.now()) - t.seg.start) / 6000) / 10;
      if (min < 0.1) return;
      var cur = (Store.doc.focus || {})[t.seg.id];
      if (!end && cur && Math.abs((cur.min || 0) - min) < 0.95) return;
      Store.setFocus(t.seg.id, { day: todayISOOf(new Date(t.seg.start)), start: t.seg.start, min: min });
    },
    start: function () {
      var t = this.state(); if (t.endAt) return;
      var left = t.left != null && t.left > 0 ? t.left : t.mins * 60000;
      t.endAt = Date.now() + left; t.left = null; t.seg = { id: uid(), start: Date.now() };
      this.save(t);
    },
    pause: function () {
      var t = this.state(); if (!t.endAt) return;
      this.log(t, Math.min(Date.now(), t.endAt));
      t.left = Math.max(0, t.endAt - Date.now()); t.endAt = null; t.seg = null;
      this.save(t);
    },
    reset: function () { var t = this.state(); if (t.endAt) this.log(t, Math.min(Date.now(), t.endAt)); this.save({ mins: t.mins }); },
    setLength: function (m) { var t = this.state(); if (t.endAt) this.log(t, Math.min(Date.now(), t.endAt)); this.save({ mins: m }); },
    addManual: function (minutes, day) { Store.setFocus(uid(), { day: day || todayISO(), start: Date.now(), min: minutes, manual: true }); },
    tick: function () {
      var t = this.state();
      if (t.endAt && Date.now() >= t.endAt) {
        this.log(t, t.endAt);
        this.save({ mins: t.mins });
        chime();
        var title = document.title; document.title = '✓ Focus block done';
        setTimeout(function () { document.title = title; }, 60000);
        return;
      }
      if (t.endAt) this.log(t);
      this.emit();
    }
  };
  function todayISOOf(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function fmtClock(ms) { var s = Math.ceil(ms / 1000); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }
  function paintPill() {
    var pill = document.getElementById('focusPill'); if (!pill) return;
    var on = Focus.running(), was = pill.hidden;
    pill.hidden = !on || currentPage === 'home';
    if (on) pill.querySelector('b').textContent = fmtClock(Focus.left());
    if (pill.hidden !== was) fitTop();
  }
  function chime() {
    try {
      var ac = new (window.AudioContext || window.webkitAudioContext)();
      [0, .25, .5].forEach(function (d, i) {
        var o = ac.createOscillator(), g = ac.createGain();
        o.frequency.value = [660, 880, 990][i]; o.connect(g); g.connect(ac.destination);
        g.gain.setValueAtTime(.0001, ac.currentTime + d);
        g.gain.exponentialRampToValueAtTime(.2, ac.currentTime + d + .02);
        g.gain.exponentialRampToValueAtTime(.0001, ac.currentTime + d + .6);
        o.start(ac.currentTime + d); o.stop(ac.currentTime + d + .65);
      });
    } catch (e) { /* no audio */ }
  }

  window.Launch = {
    Store: Store, $: $, el: el, esc: esc, linkify: linkify, safeUrl: safeUrl, uid: uid,
    todayISO: todayISO, daysUntil: daysUntil, fmtDue: fmtDue, relDue: relDue, dueClass: dueClass,
    lsGet: lsGet, lsSet: lsSet, ICONS: ICONS, fmtClock: fmtClock, todayISOOf: todayISOOf,
    applyBackground: applyBackground,
    PRIO: [
      { v: 0, name: 'None' },
      { v: 1, name: 'Low' },
      { v: 2, name: 'Medium' },
      { v: 3, name: 'High' },
      { v: 4, name: 'Urgent' }
    ],
    // Each tab's script registers itself here. The first page builds the shell; later tabs are
    // swapped in without reloading (see go()), so the music player and timer keep running.
    boot: function (name, onReady) {
      pages[name] = onReady;
      if (shellBuilt) return;
      shellBuilt = true;
      currentPage = name;
      shell(name);
      var u = getUnlock();
      if (u) start(u); else { lsDel(UNLOCK_KEY); showLock(); }
    },
    go: function (url) { return go(url); },
    listen: function (target, type, fn, opt) { target.addEventListener(type, fn, opt); scoped(function () { target.removeEventListener(type, fn, opt); }); },
    every: function (fn, ms) { var id = setInterval(fn, ms); scoped(function () { clearInterval(id); }); return id; },
    onStore: function (fn) { scoped(Store.on(fn)); },
    scoped: function (off) { if (typeof off === 'function') scoped(off); },
    Focus: Focus,
    MusicWin: MusicWin,
    Dock: Dock,
    lock: function (message) {
      lsDel(UNLOCK_KEY);
      // Keep only the encrypted copy on this device; it's useless without the password.
      Store.unlock = null;
      clearInterval(lockTimer);
      try { if (message) sessionStorage.setItem('launch.lockmsg', message); } catch (e) { /* ignore */ }
      Store.dirty = false;
      location.reload();
    }
  };

  // Show a message from the last lock (e.g. "8 hours are up") on the lock screen.
  var pendingMsg = null;
  try { pendingMsg = sessionStorage.getItem('launch.lockmsg'); sessionStorage.removeItem('launch.lockmsg'); } catch (e) { /* ignore */ }
  var origShowLock = showLock;
  showLock = function (m) { origShowLock(m || pendingMsg); };
})();
