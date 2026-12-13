/* Applications: the studies charted by the Generative Immersion scoping review, one row per study.
   Data: applications/studies.json. Every coded variable is a column; each column header sorts on click and
   carries a filter (the button under its name). State lives in the URL hash so any filtered view can be linked. */
(function () {
  'use strict';

  var $ = function (s, el) { return (el || document).querySelector(s); };
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  function asArr(v) { return Array.isArray(v) ? v : (v == null || v === '' ? [] : [v]); }

  var LEVEL_NAMES = ['0 · none reported', '1 · experience', '2 · outcome', '3 · function'];
  var N_BINS = ['Under 20', '20–49', '50–99', '100–199', '200 or more', 'Not reported'];
  var MISSING = { 'Not reported': 1, 'None named': 1 };
  function nBin(n) {
    if (n === '' || n == null) return N_BINS[5];
    n = +n;
    return n < 20 ? N_BINS[0] : n < 50 ? N_BINS[1] : n < 100 ? N_BINS[2] : n < 200 ? N_BINS[3] : N_BINS[4];
  }

  var GROUPS = [
    { g: 'study', label: 'Study and sample' },
    { g: 'sit', label: 'Generated situation' },
    { g: 'val', label: 'Validity evidence' },
    { g: 'sum', label: 'Summary' }
  ];
  /* k: the column's key in the URL hash (the keys of the earlier version of this page are kept, so old links still work).
     Columns without k are free text: the search box covers them. find: the filter list gets its own search field. */
  var COLS = [
    { id: 'year', k: 'y', g: 'study', label: 'Year', cls: 'c-year num' },
    { id: 'venue', k: 'v', g: 'study', label: 'Outlet', cls: 'c-venue', find: true },
    { id: 'outlet', k: 'out', g: 'study', label: 'Type', cls: 'c-type' },
    { id: 'discipline', k: 'di', g: 'study', label: 'Discipline', cls: 'c-cat' },
    { id: 'area', k: 'a', g: 'study', label: 'Application area', cls: 'c-wide' },
    { id: 'purpose', k: 'p', g: 'study', label: 'Purpose', cls: 'c-cat' },
    { id: 'population', k: 'pop', g: 'study', label: 'Participants', cls: 'c-cat' },
    { id: 'n', k: 'n', g: 'study', label: 'N', cls: 'c-n num' },
    { id: 'design', k: 'ds', g: 'study', label: 'Design', cls: 'c-cat' },
    { id: 'generated', g: 'sit', label: 'What is generated', cls: 'c-text' },
    { id: 'component', k: 'g', g: 'sit', label: 'Generated part', cls: 'c-wide' },
    { id: 'interaction', k: 'i', g: 'sit', label: 'Interaction', cls: 'c-cat' },
    { id: 'timing', k: 't', g: 'sit', label: 'Timing', cls: 'c-cat' },
    { id: 'production', k: 'pr', g: 'sit', label: 'Production', cls: 'c-cat' },
    { id: 'delivery', k: 'de', g: 'sit', label: 'Delivery', cls: 'c-cat' },
    { id: 'steering', k: 'st', g: 'sit', label: 'Steered by', cls: 'c-cat' },
    { id: 'modality', k: 'm', g: 'sit', label: 'Model type', cls: 'c-cat' },
    { id: 'models', k: 'mf', g: 'sit', label: 'Models named', cls: 'c-models', find: true },
    { id: 'comparison', k: 'c', g: 'val', label: 'Compared with', cls: 'c-wide' },
    { id: 'exp', k: 'ex', g: 'val', label: 'Experience level', cls: 'c-exp' },
    { id: 'out_level', k: 'ou', g: 'val', label: 'Outcome level', cls: 'c-cat' },
    { id: 'fun_level', k: 'fu', g: 'val', label: 'Function level', cls: 'c-cat' },
    { id: 'level', k: 'l', g: 'val', label: 'Highest level', cls: 'c-level' },
    { id: 'opportunity', k: 'o', g: 'val', label: 'Uses generation to', cls: 'c-wide' },
    { id: 'disclosure', k: 'dis', g: 'val', label: 'AI disclosed', cls: 'c-cat' },
    { id: 'coded_from', k: 'cf', g: 'sum', label: 'Coded from', cls: 'c-cat' },
    { id: 'summary', g: 'sum', label: 'Summary', cls: 'c-sum' }
  ];
  var COL = {};
  COLS.forEach(function (c) { COL[c.id] = c; });
  var FILTERS = COLS.filter(function (c) { return c.k; });

  var DATA = null, ORDER = {}, list = [], openIdx = -1;
  var state = { view: 'table', q: '', sort: { col: 'year', dir: 'desc' }, sel: {}, hide: new Set(), open: '' };

  /* the values a study has in a column, as used by the column's filter */
  function vals(s, c) {
    switch (c.id) {
      case 'year': return s.year ? [String(s.year)] : ['Not reported'];
      case 'venue': return s.venue ? [s.venue] : ['Not reported'];
      case 'n': return [nBin(s.n)];
      case 'exp': return [s.exp_cat || 'Not reported'];
      case 'level': return [LEVEL_NAMES[s.highest || 0]];
      case 'models': return asArr(s.model_family).length ? asArr(s.model_family) : ['None named'];
      default: return asArr(s[c.id]).length ? asArr(s[c.id]) : ['Not reported'];
    }
  }
  /* the order of a column's values: the codebook where there is one, otherwise by frequency */
  function valueOrder(c) {
    if (c._order) return c._order;
    var o, counts = {};
    DATA.studies.forEach(function (s) { vals(s, c).forEach(function (v) { counts[v] = (counts[v] || 0) + 1; }); });
    if (c.id === 'level') o = LEVEL_NAMES.slice().reverse();
    else if (c.id === 'n') o = N_BINS.slice();
    else if (c.id === 'year') o = Object.keys(counts).filter(function (v) { return !MISSING[v]; }).sort().reverse();
    else if (c.id === 'exp') o = (ORDER.exp_cat || []).slice();
    else if (ORDER[c.id] && !c.find) o = ORDER[c.id].slice();
    else {
      o = Object.keys(counts).sort(function (a, b) {
        return (MISSING[a] ? 1 : 0) - (MISSING[b] ? 1 : 0) || counts[b] - counts[a] || a.localeCompare(b);
      });
    }
    Object.keys(counts).forEach(function (v) { if (o.indexOf(v) < 0) o.push(v); });  // values the codebook order lacks
    c._order = o;
    return o;
  }

  /* ---------- hash state ---------- */
  function readHash() {
    var p = new URLSearchParams(location.hash.slice(1));
    state.view = p.get('view') === 'map' ? 'map' : 'table';  // "cards" in old links opens the table
    state.q = p.get('q') || '';
    var so = p.get('sort') || '';
    so = { new: 'year:desc', old: 'year:asc', author: 'study:asc', level: 'level:desc' }[so] || so;
    var m = /^([a-z_]+):(asc|desc)$/.exec(so);
    state.sort = m && (m[1] === 'study' || COL[m[1]]) ? { col: m[1], dir: m[2] } : { col: 'year', dir: 'desc' };
    state.hide = new Set((p.get('hide') || '').split('|').filter(function (g) { return GROUPS.some(function (G) { return G.g === g; }); }));
    state.open = p.get('s') || '';
    state.sel = {};
    FILTERS.forEach(function (c) {
      var v = p.get(c.k);
      state.sel[c.k] = new Set(v ? v.split('|').filter(Boolean) : []);
    });
  }
  function writeHash() {
    var p = new URLSearchParams();
    if (state.view !== 'table') p.set('view', state.view);
    if (state.q) p.set('q', state.q);
    var so = state.sort.col + ':' + state.sort.dir;
    if (so !== 'year:desc') p.set('sort', so);
    if (state.hide.size) p.set('hide', Array.from(state.hide).join('|'));
    FILTERS.forEach(function (c) { if (state.sel[c.k].size) p.set(c.k, Array.from(state.sel[c.k]).join('|')); });
    if (state.open) p.set('s', state.open);
    var h = p.toString();
    history.replaceState(null, '', h ? '#' + h : location.pathname + location.search);
  }

  /* ---------- filtering and sorting ---------- */
  function hay(s) {
    if (!s._hay) {
      s._hay = [s.title, s.authors_text, s.venue, s.domain, s.area, s.summary, s.generated, s.models, s.year,
        asArr(s.discipline).join(' '), asArr(s.component).join(' '), asArr(s.delivery).join(' '), asArr(s.purpose).join(' ')].join(' ').toLowerCase();
    }
    return s._hay;
  }
  function matches(s, skipKey) {
    if (state.q) {
      var words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
      for (var w = 0; w < words.length; w++) if (hay(s).indexOf(words[w]) < 0) return false;
    }
    for (var i = 0; i < FILTERS.length; i++) {
      var c = FILTERS[i], sel = state.sel[c.k];
      if (c.k === skipKey || !sel.size) continue;
      var vs = vals(s, c), hit = false;
      for (var j = 0; j < vs.length; j++) if (sel.has(vs[j])) { hit = true; break; }
      if (!hit) return false;
    }
    return true;
  }
  function anyFilter() { return !!state.q || FILTERS.some(function (c) { return state.sel[c.k].size; }); }
  /* sort value of a study in a column; null sorts last in either direction */
  function sortVal(s, id) {
    switch (id) {
      case 'study': return (s.authors_short || '').toLowerCase() || null;
      case 'year': return (s.year || 0) * 1e8 + (+(s.date || '').replace(/-/g, '') || 0) % 1e8;
      case 'n': return s.n === '' || s.n == null ? null : +s.n;
      case 'level': return s.highest || 0;
      case 'venue': case 'generated': case 'summary': case 'models': return (s[id] || '').toLowerCase() || null;
      default:
        var c = COL[id], v = vals(s, c)[0];
        return MISSING[v] ? null : valueOrder(c).indexOf(v);
    }
  }
  function sortList(a) {
    var id = state.sort.col, dir = state.sort.dir === 'asc' ? 1 : -1;
    return a.map(function (s) { return [sortVal(s, id), s]; }).sort(function (x, y) {
      var u = x[0], v = y[0], r = 0;
      if (u === null || v === null) r = u === v ? 0 : (u === null ? 1 : -1);
      else r = (typeof u === 'number' ? u - v : u.localeCompare(v)) * dir;
      return r || (y[1].year || 0) - (x[1].year || 0) || x[1].title.localeCompare(y[1].title);
    }).map(function (x) { return x[1]; });
  }

  /* ---------- table ---------- */
  function visibleCols() { return COLS.filter(function (c) { return !state.hide.has(c.g); }); }
  function dots(n) {
    var h = '<span class="app-dots" aria-hidden="true">';
    for (var i = 1; i <= 3; i++) h += '<i class="' + (i <= n ? 'on' : '') + '"></i>';
    return h + '</span>';
  }
  function levelBadge(s) {
    return '<span class="app-level">' + dots(s.highest || 0) + ' ' + esc(LEVEL_NAMES[s.highest || 0].split(' · ')[1]) + '</span>';
  }
  function purposeTags(s) {
    return asArr(s.purpose).map(function (p) {
      var cls = /research/i.test(p) ? 'p-research' : /training/i.test(p) ? 'p-training' : /therapy/i.test(p) ? 'p-therapy' : '';
      return '<span class="app-tag ' + cls + '">' + esc(p) + '</span>';
    }).join('');
  }
  function link(s) {
    var u = s.doi ? 'https://doi.org/' + s.doi : s.url;
    return u ? '<a class="app-link" href="' + esc(u) + '" target="_blank" rel="noopener">' + (s.doi ? 'DOI' : 'Link') + ' &#8599;</a>' : '';
  }
  function lines(arr) {
    return arr.map(function (v) { return '<span class="v' + (MISSING[v] ? ' nr' : '') + '">' + esc(v) + '</span>'; }).join('');
  }
  function clamp(text, n) { return text ? '<span class="clamp' + n + '" title="' + esc(text) + '">' + esc(text) + '</span>' : '<span class="nr">–</span>'; }
  function cell(s, c) {
    switch (c.id) {
      case 'year': return esc(s.year || '');
      case 'venue': return clamp(s.venue, 2);
      case 'purpose': return purposeTags(s);
      case 'n': return s.n === '' || s.n == null ? '<span class="nr">–</span>' : esc(s.n);
      case 'generated': return clamp(s.generated, 3);
      case 'models': return s.models ? clamp(s.models, 3) : '<span class="nr">None named</span>';
      case 'exp':
        var m = /^Yes: ([\s\S]+)$/.exec(s.exp_level || '');
        return m ? '<span class="v">Yes</span><span class="sub clamp2" title="' + esc(m[1]) + '">' + esc(m[1]) + '</span>' : lines([s.exp_cat || 'Not reported']);
      case 'level': return levelBadge(s);
      case 'summary': return clamp(s.summary, 3);
      default: return lines(vals(s, c));
    }
  }
  function filterLabel(c) {
    var sel = Array.from(state.sel[c.k]);
    return sel.length === 0 ? 'All' : sel.length === 1 ? sel[0] : sel.length + ' selected';
  }
  var CARET = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function ariaSort(id) { return state.sort.col === id ? ' aria-sort="' + (state.sort.dir === 'asc' ? 'ascending' : 'descending') + '"' : ''; }
  function sortBtn(id, label) { return '<button type="button" class="th-sort" data-sort="' + id + '" title="Sort by ' + esc(label.toLowerCase()) + '">' + esc(label) + '<i aria-hidden="true"></i></button>'; }
  function head(vc) {
    var firstOf = {};
    vc.forEach(function (c) { if (!firstOf[c.g]) firstOf[c.g] = c.id; });
    var grp = '<tr class="r-grp"><th class="c-study corner" rowspan="2" scope="col"' + ariaSort('study') + '><div class="th-in">' + sortBtn('study', 'Study') +
      '<span class="th-note">Select a title for details</span></div></th>' +
      GROUPS.map(function (G) {
        var n = vc.filter(function (c) { return c.g === G.g; }).length;
        return n ? '<th class="grp gs" colspan="' + n + '" scope="colgroup"><span>' + esc(G.label) + '</span></th>' : '';
      }).join('') + '</tr>';
    var cols = '<tr class="r-cols">' + vc.map(function (c) {
      var n = c.k ? state.sel[c.k].size : 0;
      var filter = c.k ? '<button type="button" class="th-filter' + (n ? ' on' : '') + '" data-filter="' + c.id + '" aria-haspopup="dialog" aria-expanded="false" aria-controls="colPop" aria-label="Filter ' + esc(c.label) + (n ? ', ' + n + ' selected' : '') + '"><span>' + esc(filterLabel(c)) + '</span>' + CARET + '</button>'
        : '<span class="th-free">Use the search box</span>';
      return '<th class="' + c.cls + (firstOf[c.g] === c.id ? ' gs' : '') + '" scope="col"' + ariaSort(c.id) + '><div class="th-in">' + sortBtn(c.id, c.label) + filter + '</div></th>';
    }).join('') + '</tr>';
    return '<thead>' + grp + cols + '</thead>';
  }
  function renderTable() {
    var vc = visibleCols(), firstOf = {};
    vc.forEach(function (c) { if (!firstOf[c.g]) firstOf[c.g] = c.id; });
    var body = list.map(function (s) {
      return '<tr><th class="c-study" scope="row"><button type="button" class="app-open" data-open="' + esc(s.id) + '" title="' + esc(s.title) + '">' + esc(s.title) + '</button>' +
        '<span class="app-who">' + (s.authors_short ? esc(s.authors_short) : '<span class="nr">Authors not listed</span>') + (link(s) ? ' · ' + link(s) : '') + '</span></th>' +
        vc.map(function (c) { return '<td class="' + c.cls + (firstOf[c.g] === c.id ? ' gs' : '') + '">' + cell(s, c) + '</td>'; }).join('') + '</tr>';
    }).join('');
    if (!list.length) body = '<tr><td class="app-none" colspan="' + (vc.length + 1) + '">No study matches these filters.</td></tr>';
    var el = $('#viewTable');
    el.innerHTML = '<table class="app-table">' + head(vc) + '<tbody>' + body + '</tbody></table>';
    var t = el.querySelector('table'), g = t.querySelector('.r-grp th.grp');
    if (g) t.style.setProperty('--gh', g.getBoundingClientRect().height + 'px');  // the second header row sticks below the first
  }

  /* ---------- evidence map ---------- */
  function renderMap() {
    // rows: values of four design dimensions; columns: purpose x highest validity level (the protocol's evidence-and-gap map)
    var dims = ['component', 'interaction', 'timing', 'delivery'].map(function (id) { return COL[id]; });
    var purposes = ORDER.purpose || [];
    var lv = [0, 1, 2, 3];
    var max = 1, cells = {}, rowVals = {};
    dims.forEach(function (c) {
      rowVals[c.id] = valueOrder(c).filter(function (v) {
        return v !== 'Not reported' || list.some(function (s) { return vals(s, c).indexOf(v) >= 0; });
      });
      rowVals[c.id].forEach(function (v) {
        purposes.forEach(function (p) {
          lv.forEach(function (l) {
            var n = list.filter(function (s) { return vals(s, c).indexOf(v) >= 0 && asArr(s.purpose).indexOf(p) >= 0 && (s.highest || 0) === l; }).length;
            if (n > max) max = n;
            cells[[c.id, v, p, l].join('~')] = n;
          });
        });
      });
    });
    var head1 = '<tr><th></th>' + purposes.map(function (p) { return '<th class="grp" colspan="4">' + esc(p) + '</th>'; }).join('') + '</tr>';
    var head2 = '<tr><th></th>' + purposes.map(function () { return lv.map(function (l) { return '<th title="' + esc(LEVEL_NAMES[l]) + '">L' + l + '</th>'; }).join(''); }).join('') + '</tr>';
    var body = dims.map(function (c) {
      var rows = rowVals[c.id].map(function (v) {
        return '<tr><th class="row" scope="row">' + esc(v) + '</th>' + purposes.map(function (p) {
          return lv.map(function (l) {
            var n = cells[[c.id, v, p, l].join('~')] || 0, a = n ? (0.15 + 0.85 * Math.sqrt(n / max)) : 0;
            return '<td><button type="button" class="app-cell' + (n ? (a > 0.62 ? ' dark' : '') : ' zero') + '" style="--a:' + a.toFixed(2) + '"' +
              (n ? ' data-cell="' + esc([c.k, v, p, l].join('~')) + '"' : ' disabled') + ' aria-label="' + esc(v + ', ' + p + ', level ' + l + ': ' + n + ' studies') + '">' + (n || '·') + '</button></td>';
          }).join('');
        }).join('') + '</tr>';
      }).join('');
      return '<tr><th class="dim" colspan="' + (1 + purposes.length * 4) + '">' + esc(c.label) + '</th></tr>' + rows;
    }).join('');
    $('#viewMap').innerHTML = '<p class="app-map-intro">Rows are design choices; columns cross the purpose of the study with the highest validity level it reports (L0 none, L1 experience, L2 outcome, L3 function). Empty cells are gaps. Select a cell to list its studies in the table.</p>' +
      '<table class="app-map"><thead>' + head1 + head2 + '</thead><tbody>' + body + '</tbody></table>' +
      '<p class="app-map-note">Counts follow the search box and the column filters. A study can sit in more than one row.</p>';
  }

  /* ---------- page ---------- */
  function renderStats() {
    var all = DATA.studies, years = all.map(function (s) { return s.year; }).filter(Boolean);
    var lv2 = all.filter(function (s) { return s.out_level && s.out_level !== 'Not compared'; }).length;
    var stats = [
      ['Studies', all.length],
      ['Years', Math.min.apply(null, years) + '–' + Math.max.apply(null, years)],
      ['Training or therapy', all.filter(function (s) { return asArr(s.purpose).some(function (p) { return /training|therapy/i.test(p); }); }).length],
      ['Non-generated comparison', lv2]
    ];
    $('#appStats').innerHTML = stats.map(function (x) {
      return '<div class="adv-stat"><span>' + esc(x[0]) + '</span><b>' + esc(x[1]) + '</b></div>';
    }).join('');
  }
  function renderActive() {
    var chips = [];
    FILTERS.forEach(function (c) {
      state.sel[c.k].forEach(function (v) {
        chips.push('<button type="button" class="app-active-chip" data-k="' + c.k + '" data-v="' + esc(v) + '" aria-label="Remove filter ' + esc(c.label + ': ' + v) + '"><span>' + esc(c.label) + '</span> ' + esc(v) + '<i aria-hidden="true">&times;</i></button>');
      });
    });
    $('#active').innerHTML = chips.join('');
    $('#active').hidden = !chips.length;
    $('#clear').hidden = !anyFilter();
  }
  function render() {
    list = sortList(DATA.studies.filter(function (s) { return matches(s); }));
    document.querySelectorAll('.app-view').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.view === state.view)); });
    document.querySelectorAll('.app-colgrp').forEach(function (b) { b.setAttribute('aria-pressed', String(!state.hide.has(b.dataset.g))); });
    $('#colgrps').hidden = state.view !== 'table';
    $('#hint').hidden = state.view !== 'table';
    $('#viewTable').hidden = state.view !== 'table';
    $('#viewMap').hidden = state.view !== 'map';
    if (state.view === 'table') renderTable(); else renderMap();
    renderActive();
    var n = list.length === DATA.studies.length ? DATA.studies.length + ' studies' : list.length + ' of ' + DATA.studies.length + ' studies';
    $('#count').innerHTML = esc(n) + (state.view === 'table' ? '<span class="app-count-hint"> · ' + visibleCols().length + ' columns; scroll sideways to see them all</span>' : '');
    $('#q').value = state.q;
    writeHash();
    if (pop.col) reanchor();
  }

  /* ---------- column filter popover ---------- */
  var pop = { col: null, anchor: null }, popEl = null;
  function openPop(id) {
    var c = COL[id];
    if (pop.col === c) { closePop(true); return; }
    closePop(false);
    pop.col = c;
    var base = DATA.studies.filter(function (s) { return matches(s, c.k); }), counts = {};
    base.forEach(function (s) { vals(s, c).forEach(function (v) { counts[v] = (counts[v] || 0) + 1; }); });
    var sel = state.sel[c.k], long = valueOrder(c).length > 12;
    var opts = valueOrder(c).filter(function (v) { return counts[v] || sel.has(v) || !long; }).map(function (v) {
      var n = counts[v] || 0;
      return '<label class="col-opt' + (n ? '' : ' zero') + '"><input type="checkbox" value="' + esc(v) + '"' + (sel.has(v) ? ' checked' : '') + (n || sel.has(v) ? '' : ' disabled') + '>' +
        '<span>' + esc(v) + '</span><small>' + n + '</small></label>';
    }).join('');
    popEl.innerHTML = '<div class="col-pop-head"><b id="colPopTitle">' + esc(c.label) + '</b><button type="button" class="col-pop-x" data-act="done" aria-label="Close">&times;</button></div>' +
      (c.find ? '<input class="col-pop-find" type="search" placeholder="Find a value" aria-label="Find a value" autocomplete="off">' : '') +
      '<div class="col-pop-list" role="group" aria-labelledby="colPopTitle">' + (opts || '<p class="col-pop-empty">No values under the current filters.</p>') + '</div>' +
      '<div class="col-pop-foot"><button type="button" data-act="clear">Clear</button><span class="col-pop-n"></span><button type="button" class="primary" data-act="done">Done</button></div>';
    popEl.hidden = false;
    popFoot();
    reanchor();
    var f = popEl.querySelector('.col-pop-find') || popEl.querySelector('.col-opt input:not([disabled])');
    if (f) f.focus({ preventScroll: true });
  }
  function popFoot() {
    if (!pop.col) return;  // a re-render can close the popover (see reanchor)
    var n = state.sel[pop.col.k].size;
    popEl.querySelector('.col-pop-n').textContent = n ? n + ' selected' : 'Showing all';
    popEl.querySelector('[data-act="clear"]').disabled = !n;
  }
  function closePop(focusBack) {
    if (!pop.col) return;
    if (pop.anchor) {
      pop.anchor.setAttribute('aria-expanded', 'false');
      if (focusBack) pop.anchor.focus({ preventScroll: true });
    }
    pop.col = null; pop.anchor = null;
    popEl.hidden = true;
  }
  function reanchor() {
    pop.anchor = document.querySelector('[data-filter="' + pop.col.id + '"]');
    if (!pop.anchor) { closePop(false); return; }
    pop.anchor.setAttribute('aria-expanded', 'true');
    // a re-render (e.g. the row of filter chips appearing) can push the column header out of view: bring it back
    // instead of letting place() close the popover; not on phones, where the popover is a bottom sheet
    var r = pop.anchor.getBoundingClientRect();
    if (window.innerWidth > 560 && (r.top < 0 || r.bottom > window.innerHeight)) {
      var d = r.top < 0 ? r.top - 12 : r.bottom - window.innerHeight + 12, root = document.documentElement, sb = root.style.scrollBehavior;
      root.style.scrollBehavior = 'auto'; window.scrollBy(0, d); root.style.scrollBehavior = sb;  // instant: the page scrolls smoothly by default
    }
    place();
  }
  function place() {
    if (!pop.col || !pop.anchor) return;
    if (window.innerWidth <= 560) { popEl.style.left = ''; popEl.style.top = ''; return; }  // a bottom sheet on phones (CSS)
    var r = pop.anchor.getBoundingClientRect(), corner = document.querySelector('.app-table .corner');
    var left0 = corner ? corner.getBoundingClientRect().right : 0, wrap = $('#viewTable').getBoundingClientRect();
    if (r.right < left0 + 6 || r.left > wrap.right - 6 || r.bottom < 0 || r.top > window.innerHeight) { closePop(false); return; }
    var w = popEl.offsetWidth, h = popEl.offsetHeight;
    var top = r.bottom + 6;
    if (top + h > window.innerHeight - 8 && r.top - h - 6 > 8) top = r.top - h - 6;  // open upwards when there is no room below
    popEl.style.left = Math.max(8, Math.min(r.left, window.innerWidth - w - 8)) + 'px';
    popEl.style.top = Math.max(8, top) + 'px';
  }

  /* ---------- detail dialog ---------- */
  function row(label, v) {
    v = asArr(v).join('; ');
    return v ? '<dt>' + esc(label) + '</dt><dd>' + esc(v) + '</dd>' : '';
  }
  function openStudy(id) {
    var idx = list.findIndex(function (s) { return s.id === id; });
    var s = idx >= 0 ? list[idx] : DATA.studies.filter(function (x) { return x.id === id; })[0];
    if (!s) return;
    closePop(false);
    openIdx = idx;
    state.open = s.id;
    $('#dlgBody').innerHTML =
      '<div class="app-tags">' + purposeTags(s) + asArr(s.delivery).map(function (d) { return '<span class="app-tag ghost">' + esc(d) + '</span>'; }).join('') + '</div>' +
      '<h2 id="dlgTitle">' + esc(s.title) + '</h2>' +
      '<p class="app-who">' + esc(s.authors_text) + '</p>' +
      '<p class="app-where">' + [s.year, s.venue].filter(Boolean).map(esc).join(' · ') + (s.outlet ? ' · ' + esc(s.outlet) : '') + ' ' + link(s) + '</p>' +
      (s.summary ? '<p class="app-sum">' + esc(s.summary) + '</p>' : '') +
      '<dl class="app-dl">' +
      '<dt class="sec">Study</dt>' +
      row('Discipline', s.discipline) + row('Application area', s.area) + row('Topic', s.domain) + row('Participants', s.population) + row('N', s.n) + row('Design', s.design) + row('Purpose', s.purpose) + row('Role of the situation', s.role) +
      '<dt class="sec">Generated situation</dt>' +
      row('What is generated', s.generated) + row('Generated part', s.component) + row('Interaction', s.interaction) + row('Timing', s.timing) + row('Production', s.production) + row('Delivery', s.delivery) + row('Steered by', s.steering) + row('Model type', s.modality) + row('Models named', s.models) +
      '<dt class="sec">Validity evidence</dt>' +
      row('Compared with', s.comparison) + row('Experience level', s.exp_level) + row('Outcome level', s.out_level) + row('Function level', s.fun_level) + row('Highest level', LEVEL_NAMES[s.highest || 0]) + row('Uses generation to', s.opportunity) + row('AI disclosed to participants', s.disclosure) +
      '<dt class="sec">Record</dt>' + row('Coded from', s.coded_from) + row('Review ID', s.id) +
      '</dl>';
    $('#dlgPrev').disabled = openIdx <= 0;
    $('#dlgNext').disabled = openIdx < 0 || openIdx >= list.length - 1;
    var d = $('#study');
    if (!d.open) { if (d.showModal) d.showModal(); else d.setAttribute('open', ''); }
    writeHash();
  }
  function closeStudy() {
    var d = $('#study');
    if (d.open) { if (d.close) d.close(); else d.removeAttribute('open'); }
    state.open = '';
    writeHash();
  }

  /* ---------- events ---------- */
  function bind() {
    popEl = document.createElement('div');
    popEl.id = 'colPop';
    popEl.className = 'col-pop';
    popEl.setAttribute('role', 'dialog');
    popEl.setAttribute('aria-labelledby', 'colPopTitle');
    popEl.hidden = true;
    document.body.appendChild(popEl);  // outside the glass panels, whose backdrop filter would trap a fixed element

    popEl.addEventListener('change', function (e) {
      var cb = e.target.closest('.col-opt input');
      if (!cb || !pop.col) return;
      var set = state.sel[pop.col.k];
      if (cb.checked) set.add(cb.value); else set.delete(cb.value);
      render();
      popFoot();
    });
    popEl.addEventListener('input', function (e) {
      if (!e.target.classList.contains('col-pop-find')) return;
      var q = e.target.value.trim().toLowerCase();
      popEl.querySelectorAll('.col-opt').forEach(function (o) { o.hidden = q && o.textContent.toLowerCase().indexOf(q) < 0; });
    });
    popEl.addEventListener('click', function (e) {
      var act = e.target.closest('[data-act]');
      if (!act || !pop.col) return;
      if (act.dataset.act === 'clear') {
        state.sel[pop.col.k].clear();
        popEl.querySelectorAll('.col-opt input').forEach(function (cb) { cb.checked = false; });
        render();
        popFoot();
      } else closePop(true);
    });

    document.addEventListener('click', function (e) {
      if (pop.col && !e.target.closest('#colPop') && !e.target.closest('[data-filter]')) closePop(false);
      var fb = e.target.closest('[data-filter]');
      if (fb) { openPop(fb.dataset.filter); return; }
      var sb = e.target.closest('[data-sort]');
      if (sb) {
        var id = sb.dataset.sort;
        state.sort = state.sort.col === id ? { col: id, dir: state.sort.dir === 'asc' ? 'desc' : 'asc' }
          : { col: id, dir: ['year', 'n', 'level'].indexOf(id) >= 0 ? 'desc' : 'asc' };
        render();
        var again = document.querySelector('[data-sort="' + id + '"]');
        if (again) again.focus({ preventScroll: true });
        return;
      }
      var chip = e.target.closest('.app-active-chip');
      if (chip) { state.sel[chip.dataset.k].delete(chip.dataset.v); render(); return; }
      var cg = e.target.closest('.app-colgrp');
      if (cg) {
        if (state.hide.has(cg.dataset.g)) state.hide.delete(cg.dataset.g);
        else if (state.hide.size < GROUPS.length - 1) state.hide.add(cg.dataset.g);  // keep at least one group
        render();
        return;
      }
      var op = e.target.closest('[data-open]');
      if (op) { openStudy(op.dataset.open); return; }
      var cell = e.target.closest('[data-cell]');
      if (cell) {
        var parts = cell.dataset.cell.split('~');
        state.sel[parts[0]] = new Set([parts[1]]);
        state.sel.p = new Set([parts[2]]);
        state.sel.l = new Set([LEVEL_NAMES[+parts[3]]]);
        state.view = 'table';
        render();
        $('#count').scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }
      var vb = e.target.closest('.app-view');
      if (vb) { closePop(false); state.view = vb.dataset.view; render(); }
    });
    var t;
    $('#q').addEventListener('input', function (e) { clearTimeout(t); t = setTimeout(function () { state.q = e.target.value.trim(); render(); }, 160); });
    $('#clear').addEventListener('click', function () {
      state.q = '';
      FILTERS.forEach(function (c) { state.sel[c.k] = new Set(); });
      closePop(false);
      render();
    });
    window.addEventListener('scroll', function () { if (pop.col) requestAnimationFrame(place); }, true);  // capture: the table scrolls too
    window.addEventListener('resize', function () { if (pop.col) place(); });
    $('#dlgClose').addEventListener('click', closeStudy);
    $('#study').addEventListener('close', function () { if (state.open) { state.open = ''; writeHash(); } });
    $('#study').addEventListener('click', function (e) { if (e.target === e.currentTarget) closeStudy(); });
    $('#dlgPrev').addEventListener('click', function () { if (openIdx > 0) openStudy(list[openIdx - 1].id); });
    $('#dlgNext').addEventListener('click', function () { if (openIdx >= 0 && openIdx < list.length - 1) openStudy(list[openIdx + 1].id); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && pop.col) { closePop(true); return; }
      if (!$('#study').open) return;
      if (e.key === 'ArrowLeft') $('#dlgPrev').click();
      if (e.key === 'ArrowRight') $('#dlgNext').click();
    });
    window.addEventListener('hashchange', function () { closePop(false); readHash(); render(); if (state.open) openStudy(state.open); });
  }

  fetch('studies.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (d) {
    DATA = d;
    ORDER = d.order || {};
    readHash();
    bind();
    renderStats();
    $('#loading').remove();
    document.querySelectorAll('[data-meta]').forEach(function (el) { if (d.meta && d.meta[el.dataset.meta]) el.textContent = d.meta[el.dataset.meta]; });
    render();
    if (state.open) openStudy(state.open);
  }).catch(function () {
    $('#loading').textContent = 'The studies could not be loaded. They are also in the Excel table linked above.';
  });
})();
