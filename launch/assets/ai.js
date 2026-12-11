/* AI updates: skills and tools from Ranran's RedNote likes and collections, checked every week by Claude.
   The list lives in /launch/AI-updates/items.json (written by the weekly check, which also installs the
   skills it has read and found safe and marks them "installed"). The two guides on the
   "Learn skills" and "Coordinate agents" views live in /launch/AI-updates/collections.json: the text is
   hand-written, and the weekly check adds new notes and tools to them. Your own marks (installed, hidden)
   are saved in the encrypted launch pad like your tasks.
   Cards are picture-first: a preview of the tool, its name and one line; details sit in icon tooltips. */
(function () {
  'use strict';
  var L = window.Launch, S = L.Store, $ = L.$, esc = L.esc;
  var DATA_URL = '/launch/AI-updates/items.json';
  var GUIDE_URL = '/launch/AI-updates/collections.json';
  var GUIDE_CSS = '/launch/assets/ai-guides.css?v=1';
  var FILTER_KEY = 'launch.ai.filter.v1';
  var VIEW_KEY = 'launch.ai.view.v1';
  var NEW_DAYS = 7;

  // Tabs are swapped in without a reload and only their scripts come along, so this page adds the
  // guide stylesheet itself (index.html links it too, for a direct visit).
  (function () {
    var path = GUIDE_CSS.split('?')[0];
    var have = Array.prototype.some.call(document.querySelectorAll('link[rel="stylesheet"]'), function (l) {
      return (l.getAttribute('href') || '').split('?')[0] === path;
    });
    if (!have) { var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = GUIDE_CSS; document.head.appendChild(l); }
  })();

  var KINDS = [
    { k: 'skill', name: 'Skills', one: 'Skill', c: '#86e3a6' },
    { k: 'mcp-plugin', name: 'MCP & plugins', one: 'MCP · plugin', c: '#8fd0ff' },
    { k: 'open-source', name: 'Open source', one: 'Open source', c: '#c8b5ff' },
    { k: 'web-tool', name: 'AI tools & models', one: 'AI tool', c: '#ffd66e' },
    { k: 'design-resource', name: 'Design resources', one: 'Design', c: '#ffb0cf' },
    { k: 'prompts', name: 'Prompts', one: 'Prompts', c: '#ffa463' },
    { k: 'guide', name: 'Guides & how-tos', one: 'Guide', c: '#eee3c6' },
    { k: 'hardware', name: 'Hardware', one: 'Hardware', c: '#93e6dc' }
  ];
  var KIND = {};
  KINDS.forEach(function (x) { KIND[x.k] = x; });
  function kindOf(it) {
    if (KIND[it.kind]) return it.kind;
    return it.kind === 'model' ? 'web-tool' : 'open-source';
  }

  var ICON = {
    check: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
    hide: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17.9 17.9A10 10 0 0 1 12 20c-7 0-11-8-11-8a18.5 18.5 0 0 1 5.1-5.9"/><path d="M9.9 4.2A9 9 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.2 3.2"/><path d="M14.1 14.1a3 3 0 1 1-4.2-4.2"/><path d="m1 1 22 22"/></svg>',
    show: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>',
    copy: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2.5"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>',
    info: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.4"/></svg>',
    // "Saved from RedNote": a small red notebook, no words.
    note: '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><rect x="4" y="2.5" width="16" height="19" rx="4" fill="#ff2442"/><path d="M8.5 8h7M8.5 12h7M8.5 16h4.5" stroke="#fff" stroke-width="1.9" stroke-linecap="round"/></svg>'
  };

  // One small picture per way of coordinating agents (collections.json "icon").
  function glyph(paths) {
    return '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + paths + '</svg>';
  }
  var GLYPH = {
    parallel: glyph('<path d="M8 6h12M8 12h12M8 18h12"/><circle cx="4.5" cy="6" r="1.5"/><circle cx="4.5" cy="12" r="1.5"/><circle cx="4.5" cy="18" r="1.5"/>'),
    lead: glyph('<circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2"/><circle cx="12" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 7.5v9.5M10.4 6.9 6 17.2M13.6 6.9 18 17.2"/>'),
    review: glyph('<path d="M20 11a8 8 0 0 0-14.3-4.9L4 8"/><path d="M4 4v4h4"/><path d="M4 13a8 8 0 0 0 14.3 4.9L20 16"/><path d="M20 20v-4h-4"/><path d="m9.5 12 1.8 1.8 3.4-3.6"/>'),
    roles: glyph('<circle cx="12" cy="7" r="2.6"/><circle cx="5" cy="10" r="2.1"/><circle cx="19" cy="10" r="2.1"/><path d="M7.5 20v-1.5a4.5 4.5 0 0 1 9 0V20"/><path d="M1.8 19v-1a3.3 3.3 0 0 1 4.4-3.1M22.2 19v-1a3.3 3.3 0 0 0-4.4-3.1"/>'),
    board: glyph('<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M9 4v16M15 4v16"/><path d="M5 8h2M11 8h2M11 11h2M17 8h2"/>'),
    swarm: glyph('<path d="m4 4 5 12 1.6-4.4L15 10z"/><path d="m14 13 3 7 .9-2.6L20.5 16z"/><circle cx="18.5" cy="5.5" r="1.2"/><circle cx="6" cy="19.5" r="1.2"/>'),
    memory: glyph('<path d="M4 6.5C4 5 7.6 3.5 12 3.5S20 5 20 6.5 16.4 9.5 12 9.5 4 8 4 6.5z"/><path d="M4 6.5v5c0 1.5 3.6 3 8 3s8-1.5 8-3v-5"/><path d="M4 11.5v5c0 1.5 3.6 3 8 3s8-1.5 8-3v-5"/>')
  };

  /* ---------- data ---------- */
  var data = null, guide = null, loadError = null, guideError = null, byId = {};
  function getJSON(url) {
    return fetch(url, { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }
  function load() {
    var a = getJSON(DATA_URL).then(function (j) { data = j; loadError = null; }, function (e) { loadError = e; });
    var b = getJSON(GUIDE_URL).then(function (j) { guide = j; guideError = null; }, function (e) { guideError = e; });
    return Promise.all([a, b]);
  }

  /* ---------- small helpers ---------- */
  function todayUTC() { var t = new Date(); return Date.UTC(t.getFullYear(), t.getMonth(), t.getDate()); }
  function daysAgo(iso) {
    if (!iso) return Infinity;
    var p = String(iso).slice(0, 10).split('-').map(Number);
    return Math.round((todayUTC() - Date.UTC(p[0], p[1] - 1, p[2])) / 86400000);
  }
  function isNew(it) { return !!(data && it.found && it.found > (data.baseline || '') && daysAgo(it.found) <= NEW_DAYS); }
  function dateOf(iso, opts) {
    if (!iso) return '';
    var p = String(iso).slice(0, 10).split('-').map(Number);
    return new Date(p[0], p[1] - 1, p[2]).toLocaleDateString('en-GB', opts || { day: 'numeric', month: 'short', year: 'numeric' });
  }
  function fmtStars(n) {
    if (n == null || n === '' || isNaN(n)) return '';
    n = Number(n);
    if (n >= 1e6) return (n / 1e6).toFixed(1).replace(/\.0$/, '') + 'M';
    if (n >= 1e5) return Math.round(n / 1000) + 'k';
    if (n >= 1000) return (n / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
    return String(n);
  }
  function host(u) { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } }
  function ghPath(u) { var m = String(u || '').match(/github\.com\/([^\/\s]+\/[^\/\s#?]+)/i); return m ? m[1].replace(/\.git$/, '') : ''; }
  function linkLabel(u) {
    if (ghPath(u)) return 'GitHub';
    var h = host(u);
    return /(^|\.)xiaohongshu\.com$/.test(h) ? 'RedNote' : (h || 'Open');
  }
  function noteUrl(n) { return 'https://www.xiaohongshu.com/explore/' + encodeURIComponent(n.id); }
  function newest(it) { var d = ''; (it.sources || []).forEach(function (n) { if (n.date > d) d = n.date; }); return d; }
  function hue(s) { var h = 0; s = String(s); for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 360; return h; }
  function topicOf(it, t) { return Array.isArray(it.topics) && it.topics.indexOf(t) !== -1; }
  // Guide text: plain text with `code` and **bold** only (escaped first).
  function fmt(s) {
    return esc(String(s || '')).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  }

  // The install command, when the "install" text has one (in backticks or starting with a known tool).
  var CMD = /^(npx|npm|pnpm|yarn|pip3?|uvx?|brew|git|docker|curl|claude|\/plugin|cargo|go)\b/;
  function commandOf(s) {
    s = String(s || '');
    var tick = s.match(/`([^`]+)`/);
    if (tick) return tick[1];
    return CMD.test(s.trim()) ? s.trim() : '';
  }

  // "Install with Claude" opens a new Claude chat with the request already written.
  function claudeUrl(it) {
    var link = it.linkKind === 'search' ? '' : (it.link || it.site || ''), p;
    if (kindOf(it) === 'skill') {
      p = 'Please install the agent skill "' + it.name + '" for me' + (link ? ': ' + link : '.') + '\n\n' +
        'First review it for safety: read its SKILL.md and every script or file it ships, and tell me if anything runs remote code, reads credentials or keys, or sends data elsewhere. If the repo holds several skills, list them and ask which ones I want.\n\n' +
        'If it is clean, install it on my Mac for both Claude Code and Codex, pinned to the commit you reviewed: npx skills add OWNER/REPO@COMMIT --skill NAME -g -a claude-code -a codex -y (rename a skill whose name is already taken). If you can’t run commands on my Mac from this chat, give me that exact command to paste into Claude Code.';
    } else {
      p = 'Help me set up "' + it.name + '"' + (link ? ' (' + link + ')' : '') + ' with Claude. ' +
        'First check what it needs and review it for safety (remote code, credentials, data sent elsewhere), then walk me through connecting it, or package it as a plugin if that applies.';
    }
    return 'https://claude.ai/new?q=' + encodeURIComponent(p);
  }

  /* ---------- filters and view (remembered on this device) ---------- */
  var filter = Object.assign({ q: '', kind: 'all', hidden: false }, L.lsGet(FILTER_KEY) || {});
  function saveFilter() { L.lsSet(FILTER_KEY, { kind: filter.kind, hidden: filter.hidden }); }

  var VIEWS = ['tools', 'learn', 'agents'];
  var view = 'tools';
  function viewFromHash() {
    var h = String(location.hash || '').replace(/^#/, '');
    return VIEWS.indexOf(h) !== -1 ? h : '';
  }

  function shownHere(it) { var st = S.aiState(it.id) || {}; return !st.hidden || filter.hidden; }
  function matches(it) {
    if (!shownHere(it)) return false;
    if (filter.kind !== 'all' && kindOf(it) !== filter.kind) return false;
    var q = filter.q.trim().toLowerCase();
    if (!q) return true;
    var hay = [it.name, it.summary, it.install, it.note, it.link, it.site, (it.tags || []).join(' ')]
      .concat((it.sources || []).map(function (n) { return n.title + ' ' + n.author; })).join(' ').toLowerCase();
    return q.split(/\s+/).every(function (w) { return hay.indexOf(w) !== -1; });
  }
  function hasRealLink(it) { return !!(it.link || it.site) && it.linkKind !== 'search'; }
  function sortItems(a, b) {
    var na = isNew(a), nb = isNew(b);
    if (na !== nb) return na ? -1 : 1;
    var la = hasRealLink(a), lb = hasRealLink(b);
    if (la !== lb) return la ? -1 : 1;
    var ia = !!a.img, ib = !!b.img;
    if (ia !== ib) return ia ? -1 : 1;
    if ((a.found || '') !== (b.found || '')) return (b.found || '') < (a.found || '') ? -1 : 1;
    var da = newest(a), db = newest(b);
    if (da !== db) return db < da ? -1 : 1;
    var sa = Number(a.stars) || 0, sb = Number(b.stars) || 0;
    if (sa !== sb) return sb - sa;
    return String(a.name).localeCompare(String(b.name));
  }

  /* ---------- rendering: tool cards ---------- */
  // A colour poster with the name, for tools without a picture.
  function tile(it) {
    var name = String(it.name).replace(/\s*\([^)]*\)\s*$/, '');
    return '<div class="ai-tile" style="--h:' + hue(it.id) + '"><span>' + esc(name) + '</span></div>';
  }
  function cover(it, link) {
    var inner = it.img
      ? '<img src="' + esc(it.img) + '" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer"' + (/mshots/.test(it.img) ? ' data-shot="1"' : '') + '>'
      : tile(it);
    return link
      ? '<a class="ai-cover" href="' + esc(link) + '" target="_blank" rel="noopener" tabindex="-1" aria-hidden="true">' + inner + '</a>'
      : '<div class="ai-cover">' + inner + '</div>';
  }

  function card(it) {
    var k = KIND[kindOf(it)], st = S.aiState(it.id) || {};
    var done = st.installed || !!it.installed; // it.installed: Claude installed it on her Mac
    var link = L.safeUrl(it.link || it.site);
    var stars = fmtStars(it.stars), src = it.sources || [], first = src[0];
    var canInstall = (k.k === 'skill' || k.k === 'mcp-plugin') && !!(it.link || it.site);
    var cmd = commandOf(it.install);
    var prompts = Array.isArray(it.prompts) ? it.prompts : [];
    var info = [it.install && !cmd ? 'Get it: ' + it.install : '', it.note, it.review,
      it.linkKind === 'search' ? 'No official link confirmed yet; the button searches for it.' : ''].filter(Boolean).join('\n');
    var noteTip = first ? (first.via === 'search' ? 'Found by Claude on RedNote (not in your saves): ' : 'Saved from RedNote: ') + first.title + (first.author ? ' · ' + first.author : '') + (src.length > 1 ? ' (+' + (src.length - 1) + ' more)' : '') : '';
    return '<article class="ai-item' + (done ? ' is-installed' : '') + (st.hidden ? ' is-hidden' : '') + '" data-id="' + esc(it.id) + '" style="--k:' + k.c + '">' +
      cover(it, link) +
      '<div class="ai-body">' +
      '<div class="ai-item-top">' +
      '<span class="ai-kind">' + esc(k.one) + '</span>' +
      (isNew(it) ? '<span class="ai-tag new">New</span>' : '') +
      (done ? '<span class="ai-tag done"' + (it.installed ? ' title="Installed on your Mac by Claude on ' + esc(it.installed) + ', for Claude Code and Codex"' : '') + '>Installed</span>' : '') +
      (it.plugin && !done ? '<span class="ai-tag sent" title="Packaged as a plugin by Claude’s check">Plugin ready</span>' : '') +
      '<span class="spacer"></span>' +
      (stars ? '<span class="ai-stars" title="GitHub stars as reported in the RedNote post">★ ' + esc(stars) + '</span>' : '') +
      '<span class="ai-marks">' +
      (it.installed ? '' : '<button type="button" class="icon-btn ai-mark" data-act="installed" aria-pressed="' + (st.installed ? 'true' : 'false') + '" title="' + (st.installed ? 'Marked as installed — click to undo' : 'Mark as installed') + '" aria-label="Mark ' + esc(it.name) + ' as installed">' + ICON.check + '</button>') +
      '<button type="button" class="icon-btn ai-mark" data-act="hidden" aria-pressed="' + (st.hidden ? 'true' : 'false') + '" title="' + (st.hidden ? 'Show again' : 'Not interested — hide') + '" aria-label="' + (st.hidden ? 'Show ' : 'Hide ') + esc(it.name) + '">' + (st.hidden ? ICON.show : ICON.hide) + '</button>' +
      '</span>' +
      '</div>' +
      '<h3>' + (link ? '<a href="' + esc(link) + '" target="_blank" rel="noopener">' + esc(it.name) + '</a>' : esc(it.name)) + '</h3>' +
      (it.summary ? '<p class="ai-sum" title="' + esc(it.summary) + '">' + esc(it.summary) + '</p>' : '') +
      '<div class="ai-actions">' +
      (canInstall && !done
        ? '<a class="btn small primary" href="' + esc(claudeUrl(it)) + '" target="_blank" rel="noopener" title="Opens a new Claude chat that reviews it and installs it for you">' + (k.k === 'skill' ? 'Install with Claude' : 'Set up with Claude') + '</a>'
        : (link ? (it.linkKind === 'search'
          ? '<a class="btn small ghost" href="' + esc(link) + '" target="_blank" rel="noopener">Search ' + L.ICONS.ext + '</a>'
          : '<a class="btn small" href="' + esc(link) + '" target="_blank" rel="noopener">' + esc(linkLabel(link)) + ' ' + L.ICONS.ext + '</a>') : '')) +
      '<span class="ai-icons">' +
      (canInstall && !done && link ? '<a class="icon-btn" href="' + esc(link) + '" target="_blank" rel="noopener" title="Open ' + esc(linkLabel(link) === 'GitHub' ? 'on GitHub' : linkLabel(link)) + '" aria-label="Open ' + esc(it.name) + '">' + L.ICONS.ext + '</a>' : '') +
      (cmd ? '<button type="button" class="icon-btn ai-copy" data-copy="' + esc(cmd) + '" title="Copy install command: ' + esc(cmd) + '" aria-label="Copy install command">' + ICON.copy + '</button>' : '') +
      (prompts.length ? '<button type="button" class="icon-btn ai-copy" data-copy="' + esc(prompts.join('\n\n')) + '" title="Copy all ' + prompts.length + ' prompts" aria-label="Copy the prompts">' + ICON.copy + '</button>' : '') +
      (info ? '<span class="icon-btn ai-info" tabindex="0" role="img" title="' + esc(info) + '" aria-label="' + esc(info) + '">' + ICON.info + '</span>' : '') +
      (first ? '<a class="icon-btn ai-note" href="' + esc(noteUrl(first)) + '" target="_blank" rel="noopener" title="' + esc(noteTip) + '" aria-label="Open the RedNote post it came from">' + ICON.note + '</a>' : '') +
      '</span>' +
      '</div>' +
      '</div>' +
      '</article>';
  }

  function renderStats(all) {
    var box = $('#aiStats'); if (!box) return;
    var n = function (k) { return all.filter(function (it) { return kindOf(it) === k; }).length; };
    var fresh = all.filter(isNew).length;
    var installed = all.filter(function (it) { var s = S.aiState(it.id); return it.installed || (s && s.installed); }).length;
    var checked = data && data.checked ? new Date(data.checked) : null;
    var tools = all.filter(function (it) { return kindOf(it) !== 'guide'; }).length;
    var tiles = [
      ['Tools', tools, 'from ' + ((data && data.noteCount) || 0) + ' saved notes'],
      ['Skills', n('skill'), 'installable in Claude'],
      ['New this week', fresh, fresh ? 'marked New below' : 'nothing new yet'],
      ['Installed', installed, 'by Claude or by you']
    ];
    box.innerHTML = tiles.map(function (t) {
      return '<div class="ai-stat"><span>' + esc(t[0]) + '</span><b>' + esc(t[1]) + '</b><small>' + esc(t[2]) + '</small></div>';
    }).join('');
    var sub = $('#aiSub');
    if (sub && checked && !isNaN(checked)) {
      sub.textContent = 'Skills, tools and resources you saved. Last checked ' +
        checked.toLocaleDateString('en-GB', { day: 'numeric', month: 'long' }) + ', ' +
        checked.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) + '.';
    }
  }

  function renderBanner() {
    var b = $('#aiBanner'); if (!b) return;
    var msg = '';
    var st = data && data.status;
    if (st && st.state && st.state !== 'ok') msg = st.message || 'The last check didn’t finish.';
    else if (data && data.checked) {
      var age = Math.floor((Date.now() - new Date(data.checked).getTime()) / 86400000);
      if (age >= ((data.everyDays || 1) + 1)) msg = 'The last check was ' + age + ' days ago. Your computer may have been off, or RedNote logged out of Claude’s browser. The next check catches up on everything you saved in between.';
    }
    b.innerHTML = msg ? '<div class="ai-banner" role="status">' + esc(msg) + '</div>' : '';
  }

  function renderChips(all) {
    var box = $('#aiKinds'); if (!box) return;
    var counts = {};
    all.forEach(function (it) {
      if (!shownHere(it)) return;
      counts[kindOf(it)] = (counts[kindOf(it)] || 0) + 1;
    });
    var chips = [{ k: 'all', name: 'All' }].concat(KINDS.filter(function (x) { return counts[x.k]; }));
    if (filter.kind !== 'all' && !counts[filter.kind]) filter.kind = 'all';
    box.innerHTML = chips.map(function (x) {
      var on = filter.kind === x.k;
      return '<button type="button" class="chip' + (on ? ' on' : '') + '" data-kind="' + esc(x.k) + '" aria-pressed="' + on + '"' + (x.c ? ' style="--p:' + x.c + '"' : '') + '>' +
        (x.c ? '<i></i>' : '') + esc(x.name) + (x.k !== 'all' ? ' <span class="ai-count">' + counts[x.k] + '</span>' : '') + '</button>';
    }).join('');
  }

  function renderList(all) {
    var wrap = $('#aiList'); if (!wrap) return;
    var shown = all.filter(matches).sort(sortItems);
    if (!shown.length) {
      wrap.innerHTML = '<p class="empty">' + (filter.q ? 'Nothing matches “' + esc(filter.q) + '”.' : 'Nothing here yet.') + '</p>';
      return;
    }
    var groups = KINDS.map(function (x) { return { kind: x, items: shown.filter(function (it) { return kindOf(it) === x.k; }) }; })
      .filter(function (g) { return g.items.length; });
    wrap.innerHTML = groups.map(function (g) {
      return '<section class="ai-group" aria-label="' + esc(g.kind.name) + '" style="--k:' + g.kind.c + '">' +
        '<h2><i></i>' + esc(g.kind.name) + ' <span>' + g.items.length + '</span></h2>' +
        '<div class="ai-grid">' + g.items.map(card).join('') + '</div></section>';
    }).join('');
  }

  /* ---------- rendering: the two guides ---------- */
  // A tool from the list as a small pill that opens it.
  function toolRef(id) {
    var it = byId[id]; if (!it) return '';
    var link = L.safeUrl(it.link || it.site), k = KIND[kindOf(it)];
    var label = '<i></i>' + esc(it.name);
    var tip = esc(k.one + ' · ' + (it.summary || ''));
    return link
      ? '<a class="gd-tool" href="' + esc(link) + '" target="_blank" rel="noopener" style="--k:' + k.c + '" title="' + tip + '">' + label + '</a>'
      : '<span class="gd-tool" style="--k:' + k.c + '" title="' + tip + '">' + label + '</span>';
  }
  function linkRef(l) {
    var u = L.safeUrl(l && l.url); if (!u) return '';
    return '<a class="gd-link" href="' + esc(u) + '" target="_blank" rel="noopener" title="' + esc(l.note || host(u)) + '">' + esc(l.label || host(u)) + ' ' + L.ICONS.ext + '</a>';
  }
  function noteRef(n) {
    if (!n || !n.id) return '';
    var tip = 'Open on RedNote: ' + n.title + (n.author ? ' · ' + n.author : '') + (n.date ? ' · ' + dateOf(n.date) : '') + (n.via === 'search' ? ' (found by Claude, not in your saves)' : '');
    return '<a class="gd-note' + (n.via === 'search' ? ' found' : '') + '" href="' + esc(noteUrl(n)) + '" target="_blank" rel="noopener" title="' + esc(tip) + '">' + ICON.note +
      '<span>' + esc(n.title) + '</span>' + (n.author ? '<small>' + esc(n.author) + '</small>' : '') + '</a>';
  }
  function refsRow(label, html) {
    return html ? '<div class="gd-refs"><span class="gd-label">' + esc(label) + '</span><div class="gd-chips">' + html + '</div></div>' : '';
  }
  function tryBox(text) {
    if (!text) return '';
    var cmd = commandOf(text);
    return '<div class="gd-try"><span class="gd-label">Try</span><p>' + fmt(text) + '</p>' +
      (cmd ? '<button type="button" class="icon-btn ai-copy" data-copy="' + esc(cmd) + '" title="Copy: ' + esc(cmd) + '" aria-label="Copy the command">' + ICON.copy + '</button>' : '') + '</div>';
  }
  function guidesFor(all, topic) {
    return all.filter(function (it) { return kindOf(it) === 'guide' && topicOf(it, topic) && shownHere(it); }).sort(sortItems);
  }
  function cardsBlock(title, items, emptyText) {
    return '<section class="ai-group gd-block" style="--k:' + KIND.guide.c + '"><h2><i></i>' + esc(title) + (items.length ? ' <span>' + items.length + '</span>' : '') + '</h2>' +
      (items.length ? '<div class="ai-grid">' + items.map(card).join('') + '</div>' : '<p class="empty gd-empty">' + esc(emptyText) + '</p>') + '</section>';
  }
  function introPanel(g, extra) {
    return '<section class="panel gd-intro">' +
      '<div class="gd-intro-text"><p class="ai-eyebrow">' + esc(g.eyebrow || '') + '</p><h2>' + esc(g.title || '') + '</h2>' +
      (g.lead ? '<p class="gd-lead">' + fmt(g.lead) + '</p>' : '') + '</div>' + (extra || '') + '</section>';
  }
  function guideMissing(box) {
    box.innerHTML = '<p class="empty">' + (guideError ? 'Couldn’t load this guide (' + esc(guideError.message || 'error') + '). Check your connection and reload.' : 'Loading…') + '</p>';
  }

  function renderLearn(all) {
    var box = $('#aiLearnBody'); if (!box) return;
    var g = guide && guide.learn;
    if (!g) return guideMissing(box);
    var steps = (g.steps || []).map(function (s, i) {
      var study = (s.study || []).filter(function (x) { return byId[x.item]; }).map(function (x) {
        return '<li>' + toolRef(x.item) + '<span>' + fmt(x.why) + '</span></li>';
      }).join('');
      return '<li class="panel gd-step" id="learn-' + esc(s.id) + '">' +
        '<div class="gd-num" aria-hidden="true">' + (i + 1) + '</div>' +
        '<div class="gd-step-body">' +
        '<h3>' + esc(s.title) + '</h3>' +
        '<p>' + fmt(s.body) + '</p>' +
        (study ? '<ul class="gd-study">' + study + '</ul>' : '') +
        tryBox(s.try) +
        refsRow('Read', (s.links || []).map(linkRef).join('')) +
        refsRow('Your saves', (s.items || []).map(toolRef).join('') + (s.notes || []).map(noteRef).join('')) +
        '</div></li>';
    }).join('');
    var skills = all.filter(function (it) { return kindOf(it) === 'skill'; }).length;
    var made = Array.isArray(g.made) ? g.made : [];
    var side = '<div class="gd-facts">' +
      '<div class="ai-stat"><span>Steps</span><b>' + (g.steps || []).length + '</b><small>from reading to making</small></div>' +
      '<div class="ai-stat"><span>Skills saved</span><b>' + skills + '</b><small>to learn from</small></div>' +
      '<div class="ai-stat"><span>Made by you</span><b>' + made.length + '</b><small>' + (made.length ? esc(made.join(', ')) : 'none yet') + '</small></div>' +
      '</div>';
    box.innerHTML = introPanel(g, side) +
      '<ol class="gd-steps">' + steps + '</ol>' +
      cardsBlock('How-tos you saved', guidesFor(all, 'skills'), g.emptyGuides || 'Claude’s weekly check adds RedNote how-tos about skills here.');
  }

  function renderAgents(all) {
    var box = $('#aiAgentsBody'); if (!box) return;
    var g = guide && guide.agents;
    if (!g) return guideMissing(box);
    var pats = g.patterns || [];
    var jump = '<div class="gd-jump" role="group" aria-label="Jump to a pattern">' + pats.map(function (p) {
      return '<button type="button" class="chip gd-jumpchip" data-jump="agents-' + esc(p.id) + '">' + (GLYPH[p.icon] || '') + esc(p.short || p.name) + '</button>';
    }).join('') + '</div>';
    var cards = pats.map(function (p) {
      return '<article class="panel gd-pattern" id="agents-' + esc(p.id) + '">' +
        '<header><span class="gd-glyph" aria-hidden="true">' + (GLYPH[p.icon] || '') + '</span><div><h3>' + esc(p.name) + '</h3><p class="gd-idea">' + fmt(p.idea) + '</p></div></header>' +
        (p.how ? '<div class="gd-para"><span class="gd-label">How people do it</span><p>' + fmt(p.how) + '</p></div>' : '') +
        (p.when ? '<div class="gd-para"><span class="gd-label">Try it for</span><p>' + fmt(p.when) + '</p></div>' : '') +
        refsRow('Your tools', (p.items || []).map(toolRef).join('')) +
        refsRow('Read', (p.links || []).map(linkRef).join('')) +
        refsRow('Posts', (p.notes || []).map(noteRef).join('')) +
        '</article>';
    }).join('');
    // Every tool in this collection: the ones the patterns name, plus any the weekly check tagged.
    var ids = {};
    pats.forEach(function (p) { (p.items || []).forEach(function (id) { ids[id] = 1; }); });
    all.forEach(function (it) { if (topicOf(it, 'agents') && kindOf(it) !== 'guide') ids[it.id] = 1; });
    var tools = Object.keys(ids).map(function (id) { return byId[id]; }).filter(function (it) { return it && shownHere(it); }).sort(sortItems);
    box.innerHTML = introPanel(g, jump) +
      '<div class="gd-patterns">' + cards + '</div>' +
      cardsBlock('How-tos you saved', guidesFor(all, 'agents'), g.emptyGuides || 'Claude’s weekly check adds RedNote posts on coordinating agents here.') +
      '<section class="ai-group gd-block" style="--k:#c8b5ff"><h2><i></i>Every tool in this collection <span>' + tools.length + '</span></h2>' +
      '<div class="ai-grid">' + tools.map(card).join('') + '</div></section>';
  }

  function renderFoot() {
    var f = $('#aiFoot'); if (!f) return;
    f.textContent = (data && data.schedule) || '';
  }

  function paintViews() {
    VIEWS.forEach(function (v) {
      var sec = $('#aiView-' + v); if (sec) sec.hidden = v !== view;
    });
    var bar = $('#aiViews');
    if (bar) Array.prototype.forEach.call(bar.querySelectorAll('button[data-view]'), function (b) {
      var on = b.dataset.view === view;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function render() {
    paintViews();
    if (!data) {
      var wrap = $('#aiList');
      if (wrap && loadError) wrap.innerHTML = '<p class="empty">Couldn’t load the list (' + esc(loadError.message || 'error') + '). Check your connection and reload.</p>';
      return;
    }
    var all = (data.items || []).filter(function (it) { return it && it.id && it.name; });
    byId = {};
    all.forEach(function (it) { byId[it.id] = it; });
    renderStats(all);
    renderBanner();
    if (view === 'learn') renderLearn(all);
    else if (view === 'agents') renderAgents(all);
    else { renderChips(all); renderList(all); }
    renderFoot();
  }

  function setView(v) {
    if (VIEWS.indexOf(v) === -1 || v === view) return;
    view = v;
    L.lsSet(VIEW_KEY, v);
    try { history.replaceState(history.state, '', location.pathname + location.search + (v === 'tools' ? '' : '#' + v)); } catch (e) { /* ignore */ }
    render();
  }

  // A picture that fails to load, or a website screenshot that is still being made, becomes a colour poster.
  function toTile(img) {
    var card = img.closest('.ai-item'), it = card && byId[card.dataset.id];
    if (it) img.outerHTML = tile(it);
  }
  // GitHub draws its repo cards on demand and now and then fails while busy, so a picture that
  // fails gets two more tries; a website screenshot that is still being made gets one more look a
  // few seconds later. Only then does the card fall back to its poster.
  function retry(img, delay, max) {
    var n = +(img.dataset.tries || 0);
    if (n >= max) return toTile(img);
    img.dataset.tries = n + 1;
    img.classList.add('ai-wait');
    var src = (img.getAttribute('src') || '').replace(/[?&]try=\d+$/, '');
    setTimeout(function () {
      if (img.isConnected) img.src = src + (src.indexOf('?') < 0 ? '?' : '&') + 'try=' + (n + 1);
    }, delay * (n + 1));
  }

  function copyText(text, btn) {
    var done = function () {
      var t = btn.getAttribute('title');
      btn.classList.add('copied'); btn.setAttribute('title', 'Copied');
      setTimeout(function () { btn.classList.remove('copied'); btn.setAttribute('title', t); }, 1400);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, function () { window.prompt('Copy:', text); });
    else window.prompt('Copy:', text);
  }

  // Copy buttons, installed/hidden marks and picture retries work the same in every view.
  function bindCards(box) {
    if (!box) return;
    box.addEventListener('click', function (e) {
      var cp = e.target.closest('.ai-copy');
      if (cp) { copyText(cp.dataset.copy, cp); return; }
      var j = e.target.closest('[data-jump]');
      if (j) { var t = document.getElementById(j.dataset.jump); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
      var m = e.target.closest('.ai-mark'); if (!m) return;
      var id = m.closest('.ai-item').dataset.id, st = S.aiState(id) || {}, patch = {};
      patch[m.dataset.act] = !st[m.dataset.act];
      S.setAi(id, patch);
    });
    box.addEventListener('error', function (e) { if (e.target.tagName === 'IMG') retry(e.target, 1500, 2); }, true);
    box.addEventListener('load', function (e) {
      var im = e.target;
      if (im.tagName !== 'IMG') return;
      if (im.dataset.shot && im.naturalWidth && im.naturalWidth < 900) retry(im, 8000, 1);
      else im.classList.remove('ai-wait');
    }, true);
  }

  L.boot('ai', function () {
    var saved = L.lsGet(VIEW_KEY);
    view = viewFromHash() || (VIEWS.indexOf(saved) !== -1 ? saved : 'tools');
    var q = $('#aiQ'), hiddenBtn = $('#aiShowHidden');
    if (q) {
      q.value = filter.q;
      var t = null;
      q.addEventListener('input', function () { clearTimeout(t); t = setTimeout(function () { filter.q = q.value; render(); }, 120); });
    }
    if (hiddenBtn) {
      var paintHidden = function () { hiddenBtn.setAttribute('aria-pressed', filter.hidden ? 'true' : 'false'); hiddenBtn.textContent = filter.hidden ? 'Hide hidden' : 'Show hidden'; };
      paintHidden();
      hiddenBtn.addEventListener('click', function () { filter.hidden = !filter.hidden; saveFilter(); paintHidden(); render(); });
    }
    var kinds = $('#aiKinds');
    if (kinds) kinds.addEventListener('click', function (e) {
      var c = e.target.closest('.chip'); if (!c) return;
      filter.kind = c.dataset.kind; saveFilter(); render();
    });
    var views = $('#aiViews');
    if (views) views.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-view]'); if (b) setView(b.dataset.view);
    });
    L.listen(window, 'hashchange', function () { var v = viewFromHash(); if (v) setView(v); });
    bindCards($('#aiList'));
    bindCards($('#aiLearnBody'));
    bindCards($('#aiAgentsBody'));

    render();
    load().then(render, render);
    L.onStore(render);
  });
})();
