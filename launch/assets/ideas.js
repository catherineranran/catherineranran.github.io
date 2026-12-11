/* Research ideas: a dated log you edit in place, like a doc. Newest first.

   Privacy: the ideas live only in the encrypted launch pad vault (doc.ideas), the same one as the
   tasks. They are encrypted in the browser with a key derived from the password before they are
   saved, so neither Supabase nor this public repo ever holds anything readable.
   Agents add ideas with launch/tools/add-idea.mjs (see launch/tools/README.md).

   idea: { id, title, html, created (ms), edited (ms, set by typing here), by (optional, e.g. "Agent"), at, del } */
(function () {
  'use strict';
  var L = window.Launch, S = L.Store, $ = L.$, esc = L.esc;
  var SERIF = 'https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400;1,8..60,600&display=swap';
  var SAVE_MS = 500;

  var IC = {
    link: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>',
    ul: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1" fill="currentColor"/><circle cx="4.5" cy="12" r="1" fill="currentColor"/><circle cx="4.5" cy="18" r="1" fill="currentColor"/></svg>',
    ol: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 6h10M10 12h10M10 18h10"/><path d="M4 5l1.5-1v5M3.5 14.5c.3-.8 2.5-1 2.5.3 0 1-2.5 1.7-2.5 3.2H6" stroke-width="1.5"/></svg>',
    quote: '<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M4 18v-4.5C4 9.6 6 7 9.5 6l.7 1.6C8.4 8.4 7.6 9.7 7.5 11.5H10V18H4zm10 0v-4.5c0-3.9 2-6.5 5.5-7.5l.7 1.6c-1.8.8-2.6 2.1-2.7 3.9H20V18h-6z"/></svg>',
    trash: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/></svg>',
    lock: '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
    chev: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>'
  };

  /* ---------- clean HTML: only the formatting the page offers ---------- */
  var KEEP = { P: 'p', H2: 'h2', H3: 'h3', UL: 'ul', OL: 'ol', LI: 'li', STRONG: 'strong', B: 'strong', EM: 'em', I: 'em', A: 'a', BLOCKQUOTE: 'blockquote', BR: 'br', CODE: 'code',
    H1: 'h2', H4: 'h3', H5: 'h3', H6: 'h3', DIV: 'p' };
  var DROP = { SCRIPT: 1, STYLE: 1, IFRAME: 1, OBJECT: 1, EMBED: 1, TEMPLATE: 1, SVG: 1, MATH: 1, NOSCRIPT: 1, LINK: 1, META: 1, TITLE: 1, HEAD: 1, IMG: 1, VIDEO: 1, AUDIO: 1, FORM: 1, INPUT: 1, BUTTON: 1, SELECT: 1, TEXTAREA: 1 };
  var BLOCK = { p: 1, h2: 1, h3: 1, ul: 1, ol: 1, blockquote: 1 };
  function cleanNodes(src, out) {
    Array.prototype.forEach.call(src.childNodes, function (n) {
      if (n.nodeType === 3) { out.appendChild(document.createTextNode(n.nodeValue)); return; }
      if (n.nodeType !== 1 || DROP[n.nodeName.toUpperCase()]) return;
      var tag = KEEP[n.nodeName.toUpperCase()];
      if (!tag && n.style && /bold|[6-9]00/.test(n.style.fontWeight)) tag = 'strong';
      else if (!tag && n.style && n.style.fontStyle === 'italic') tag = 'em';
      if (!tag) { cleanNodes(n, out); return; }
      var e = document.createElement(tag);
      if (tag === 'a') {
        var href = L.safeUrl(n.getAttribute('href'));
        if (!href) { cleanNodes(n, out); return; }
        e.setAttribute('href', href);
      }
      if (tag !== 'br') cleanNodes(n, e);
      out.appendChild(e);
    });
    return out;
  }
  // Loose text and inline elements at the top level go into paragraphs; empty blocks go.
  function wrapLoose(root) {
    var kids = Array.prototype.slice.call(root.childNodes), p = null;
    kids.forEach(function (n) {
      var isBlock = n.nodeType === 1 && BLOCK[n.nodeName.toLowerCase()];
      if (isBlock) { p = null; return; }
      if (n.nodeName === 'BR' && p) { p = null; root.removeChild(n); return; }
      if (!p) { p = document.createElement('p'); root.insertBefore(p, n); }
      p.appendChild(n);
    });
    Array.prototype.slice.call(root.children).forEach(function (b) {
      if (!b.textContent.trim() && !b.querySelector('br')) root.removeChild(b);
      else if (b.nodeName === 'P' && !b.textContent.trim()) root.removeChild(b);
    });
  }
  function sanitize(html) {
    var doc = new DOMParser().parseFromString('<body>' + String(html || '') + '</body>', 'text/html');
    var out = cleanNodes(doc.body, document.createElement('div'));
    // lists may only hold items; stray content in a list becomes an item
    Array.prototype.forEach.call(out.querySelectorAll('ul, ol'), function (list) {
      Array.prototype.slice.call(list.childNodes).forEach(function (c) {
        if (c.nodeName === 'LI' || c.nodeName === 'UL' || c.nodeName === 'OL') return;
        if (c.nodeType === 3 && !c.nodeValue.trim()) { list.removeChild(c); return; }
        var li = document.createElement('li'); list.insertBefore(li, c); li.appendChild(c);
      });
    });
    // a paragraph can't hold lists, quotes or headings: lift them out
    Array.prototype.slice.call(out.querySelectorAll('p')).forEach(function (p) {
      if (!Array.prototype.some.call(p.children, function (c) { return BLOCK[c.nodeName.toLowerCase()]; })) return;
      while (p.firstChild) p.parentNode.insertBefore(p.firstChild, p);
      p.parentNode.removeChild(p);
    });
    wrapLoose(out);
    return out.innerHTML;
  }
  function textOf(html) { var d = document.createElement('div'); d.innerHTML = html || ''; return d.textContent || ''; }

  /* ---------- dates ---------- */
  function fmtStamp(ms) {
    var d = new Date(ms);
    return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }) + ' · ' +
      d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
  }
  function fmtFull(ms) {
    var d = new Date(ms);
    return d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) + ' at ' +
      d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
  }
  function fmtEdited(ms) {
    var d = new Date(ms), now = new Date();
    var sameDay = d.toDateString() === now.toDateString();
    return 'edited ' + (sameDay ? d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }));
  }

  L.boot('ideas', function () {
    if (!document.querySelector('link[href="' + SERIF + '"]')) document.head.appendChild(L.el('link', { rel: 'stylesheet', href: SERIF }));
    var paper = $('#idPaper'), list = $('#idList'), side = $('#idSide'), q = $('#idQ'), tools = $('#idTools');
    var nodes = {};        // id -> section element
    var shown = {};        // id -> { title, html } last written into the page
    var pending = {};      // id -> timer for edits not yet handed to the store
    var lastBody = null, query = '';

    tools.querySelector('[data-cmd="link"]').innerHTML = IC.link;
    tools.querySelector('[data-cmd="ul"]').innerHTML = IC.ul;
    tools.querySelector('[data-cmd="ol"]').innerHTML = IC.ol;
    tools.querySelector('[data-cmd="quote"]').innerHTML = IC.quote;
    $('#idStatus').innerHTML = IC.lock + ' Encrypted before saving · only you can read these';
    try { document.execCommand('defaultParagraphSeparator', false, 'p'); } catch (e) { /* old browser */ }

    /* ---------- one entry ---------- */
    function build(idea) {
      var s = L.el('section', { class: 'id-entry', id: 'idea-' + idea.id, 'data-id': idea.id });
      s.innerHTML =
        '<div class="id-head">' +
        '  <p class="rd-kicker id-when"><time></time><span class="id-by"></span><span class="id-edited"></span></p>' +
        '  <button type="button" class="icon-btn id-del" title="Delete this idea" aria-label="Delete this idea">' + IC.trash + '</button>' +
        '</div>' +
        '<h2 class="id-title" contenteditable="true" spellcheck="true" data-ph="Untitled idea" aria-label="Title"></h2>' +
        '<div class="id-body rd-prose" contenteditable="true" spellcheck="true" data-ph="Write the idea: the question, why it matters, a first design…" aria-label="Idea"></div>';
      nodes[idea.id] = s;
      fill(idea, true);
      return s;
    }
    function fill(idea, force) {
      var s = nodes[idea.id]; if (!s) return;
      var t = $('time', s);
      t.textContent = fmtStamp(idea.created);
      t.dateTime = new Date(idea.created).toISOString();
      t.title = 'Created ' + fmtFull(idea.created);
      $('.id-by', s).textContent = idea.by ? 'via ' + idea.by : '';
      $('.id-edited', s).textContent = idea.edited && idea.edited - idea.created > 120000 ? fmtEdited(idea.edited) : '';
      var title = $('.id-title', s), body = $('.id-body', s), was = shown[idea.id] || {};
      if (pending[idea.id]) return;   // your typing wins until it is saved
      if ((force || was.title !== idea.title) && document.activeElement !== title) title.textContent = idea.title || '';
      if ((force || was.html !== idea.html) && document.activeElement !== body) body.innerHTML = sanitize(idea.html);
      shown[idea.id] = { title: idea.title || '', html: idea.html || '' };
      emptyMarks(s);
    }
    function emptyMarks(s) {
      var title = $('.id-title', s), body = $('.id-body', s);
      title.classList.toggle('is-empty', !title.textContent.trim());
      body.classList.toggle('is-empty', !body.textContent.trim() && !body.querySelector('li, blockquote'));
    }

    /* ---------- the whole log ---------- */
    function matches(idea) {
      if (!query) return true;
      return ((idea.title || '') + ' ' + textOf(idea.html) + ' ' + (idea.by || '')).toLowerCase().indexOf(query) !== -1;
    }
    function sync() {
      var all = S.ideaList(), vis = all.filter(matches), keep = {};
      $('#idCount').textContent = all.length + (all.length === 1 ? ' idea' : ' ideas');
      var msg = $('.id-msg', paper);
      if (!vis.length) {
        Object.keys(nodes).forEach(function (id) { nodes[id].remove(); delete nodes[id]; delete shown[id]; });
        if (!msg) { msg = L.el('div', { class: 'rd-entry rd-msg id-msg' }); paper.innerHTML = ''; paper.appendChild(msg); }
        msg.innerHTML = all.length
          ? '<p>No ideas match “' + esc(q.value.trim()) + '”.</p>'
          : '<h1>Research ideas</h1><p>Your log of research ideas, newest first. Each one gets the date and time it was written.</p>' +
            '<p>Click <b>New idea</b> to start one, then type as in a doc. Headings, lists, bold, italic, links and quotes are in the toolbar; changes save on their own.</p>' +
            '<div class="rd-actions"><button type="button" class="btn primary" data-new>+ New idea</button></div>';
        paintList(all, vis);
        return;
      }
      if (msg) msg.remove();
      var wrap = $('.id-log', paper);
      if (!wrap) { wrap = L.el('div', { class: 'rd-entry id-log' }); paper.innerHTML = ''; paper.appendChild(wrap); }
      var cur = wrap.firstElementChild;
      vis.forEach(function (idea) {
        keep[idea.id] = true;
        var n = nodes[idea.id];
        if (!n) n = build(idea); else fill(idea);
        if (n === cur) { cur = cur.nextElementSibling; return; }
        wrap.insertBefore(n, cur);
      });
      Object.keys(nodes).forEach(function (id) { if (!keep[id]) { nodes[id].remove(); delete nodes[id]; delete shown[id]; } });
      paintList(all, vis);
    }

    function paintList(all, vis) {
      var groups = [], last = '';
      vis.forEach(function (idea) {
        var d = new Date(idea.created), g = d.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' });
        if (g !== last) { groups.push('<p class="rd-group">' + esc(g) + '</p>'); last = g; }
        var title = pendingTitle(idea) || 'Untitled idea';
        groups.push('<a class="rd-day id-item" href="#idea-' + esc(idea.id) + '" data-id="' + esc(idea.id) + '">' +
          '<span class="rd-d"><b>' + d.getDate() + '</b><small>' + esc(d.toLocaleDateString('en-GB', { weekday: 'short' })) + '</small></span>' +
          '<span class="rd-t"><span>' + esc(title) + '</span><small>' + esc(d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })) + (idea.by ? ' · via ' + esc(idea.by) : '') + '</small></span></a>');
      });
      list.innerHTML = groups.join('') || '<p class="rd-none">' + (all.length ? 'No matches.' : 'Nothing yet.') + '</p>';
      $('#idToggle').innerHTML = '<span>' + esc(all.length + (all.length === 1 ? ' idea' : ' ideas')) + '</span>' + IC.chev;
    }
    function pendingTitle(idea) {
      var n = nodes[idea.id];
      return n && pending[idea.id] ? $('.id-title', n).textContent.trim() : (idea.title || '').trim();
    }

    /* ---------- saving ---------- */
    function queue(id) {
      clearTimeout(pending[id]);
      pending[id] = setTimeout(function () { flush(id); }, SAVE_MS);
    }
    function flush(id) {
      if (!pending[id]) return;
      clearTimeout(pending[id]); delete pending[id];
      var n = nodes[id]; if (!n || !S.doc.ideas || !S.doc.ideas[id]) return;
      var title = $('.id-title', n).textContent.replace(/\s+/g, ' ').trim(), html = sanitize($('.id-body', n).innerHTML);
      var cur = S.doc.ideas[id];
      if (cur.title === title && cur.html === html) return;
      shown[id] = { title: title, html: html };
      S.setIdea(id, { title: title, html: html, edited: Date.now() });
    }
    function flushAll() { Object.keys(pending).forEach(flush); }
    L.scoped(flushAll);
    L.listen(document, 'visibilitychange', function () { if (document.visibilityState === 'hidden') { flushAll(); S.save(); } });
    L.listen(window, 'beforeunload', function (e) {
      if (!Object.keys(pending).length) return;
      flushAll(); S.save(); e.preventDefault(); e.returnValue = '';
    });

    /* ---------- typing ---------- */
    paper.addEventListener('input', function (e) {
      var s = e.target.closest && e.target.closest('.id-entry'); if (!s) return;
      if (e.target.classList.contains('id-body')) shortcut(e);
      emptyMarks(s);
      queue(s.dataset.id);
      if (e.target.classList.contains('id-title')) {
        var a = list.querySelector('[data-id="' + s.dataset.id + '"] .rd-t span');
        if (a) a.textContent = e.target.textContent.trim() || 'Untitled idea';
      }
    });
    paper.addEventListener('focusin', function (e) {
      var b = e.target.closest && e.target.closest('.id-body');
      if (b) { lastBody = b; if (!b.textContent.trim() && !b.querySelector('li, blockquote')) { b.innerHTML = '<p><br></p>'; place(b.firstChild, 0); } }
      paintTools();
    });
    paper.addEventListener('focusout', function (e) {
      var s = e.target.closest && e.target.closest('.id-entry');
      if (s) setTimeout(function () { if (!s.contains(document.activeElement)) flush(s.dataset.id); }, 0);
    });
    paper.addEventListener('keydown', function (e) {
      var title = e.target.closest && e.target.closest('.id-title');
      if (title && e.key === 'Enter') {
        e.preventDefault();
        var body = $('.id-body', title.parentNode); body.focus();
        place(body.firstChild || body, 0);
        return;
      }
      if (!(e.target.closest && e.target.closest('.id-body'))) return;
      if ((e.metaKey || e.ctrlKey) && (e.key === 'k' || e.key === 'K')) { e.preventDefault(); run('link'); }
    });
    // Titles are plain text: paste without formatting. The idea itself keeps headings, lists, bold, italic and links.
    paper.addEventListener('paste', function (e) {
      var target = e.target.closest && (e.target.closest('.id-title') || e.target.closest('.id-body'));
      if (!target || !e.clipboardData) return;
      e.preventDefault();
      var html = e.clipboardData.getData('text/html'), text = e.clipboardData.getData('text/plain');
      if (target.classList.contains('id-title')) { document.execCommand('insertText', false, text.replace(/\s+/g, ' ')); return; }
      if (html) { document.execCommand('insertHTML', false, sanitize(html)); return; }
      var parts = text.replace(/\r/g, '').split(/\n{2,}/);
      if (parts.length < 2) { document.execCommand('insertText', false, text); return; }
      document.execCommand('insertHTML', false, parts.map(function (p) { return '<p>' + esc(p).replace(/\n/g, '<br>') + '</p>'; }).join(''));
    });
    // Links open with ⌘-click (Ctrl-click), so a plain click still places the cursor.
    paper.addEventListener('click', function (e) {
      if (e.target.closest('[data-new]')) { newIdea(); return; }
      var del = e.target.closest('.id-del');
      if (del) {
        var s = del.closest('.id-entry'), id = s.dataset.id, idea = S.doc.ideas[id];
        flush(id);
        if (confirm('Delete “' + ((idea && idea.title) || 'Untitled idea') + '”? This can’t be undone.')) { S.setIdea(id, { del: true }); sync(); }
        return;
      }
      var a = e.target.closest('.id-body a[href]');
      if (a && (e.metaKey || e.ctrlKey)) { e.preventDefault(); window.open(a.href, '_blank', 'noopener'); }
    });
    paper.addEventListener('mouseover', function (e) {
      var a = e.target.closest && e.target.closest('.id-body a[href]');
      if (a && !a.title) a.title = a.getAttribute('href') + ' · ' + (/Mac/.test(navigator.platform) ? '⌘' : 'Ctrl') + '-click to open';
    });

    /* ---------- formatting ---------- */
    function place(node, offset) {
      if (!node) return;
      var r = document.createRange(), sel = getSelection();
      r.setStart(node, offset); r.collapse(true);
      sel.removeAllRanges(); sel.addRange(r);
    }
    function blockOf(node, body) {
      while (node && node !== body && !(node.nodeType === 1 && /^(P|H2|H3|LI|BLOCKQUOTE|DIV)$/.test(node.nodeName))) node = node.parentNode;
      return node && node !== body ? node : null;
    }
    function inside(tag) {
      var sel = getSelection(); if (!sel.rangeCount || !lastBody) return null;
      var n = sel.anchorNode;
      while (n && n !== lastBody) { if (n.nodeName === tag) return n; n = n.parentNode; }
      return null;
    }
    function activeBody() {
      var sel = getSelection(), n = sel.rangeCount ? sel.anchorNode : null;
      var b = n && (n.nodeType === 1 ? n : n.parentNode).closest && (n.nodeType === 1 ? n : n.parentNode).closest('.id-body');
      return b && b === document.activeElement ? b : null;
    }
    function run(cmd) {
      var body = activeBody();
      if (!body) {
        if (!lastBody || !document.contains(lastBody)) return;
        body = lastBody; body.focus();
      }
      lastBody = body;
      if (cmd === 'bold' || cmd === 'italic') document.execCommand(cmd);
      else if (cmd === 'h2' || cmd === 'h3') document.execCommand('formatBlock', false, inside(cmd.toUpperCase()) ? 'p' : cmd);
      else if (cmd === 'ul') { document.execCommand('insertUnorderedList'); tidy(body); }
      else if (cmd === 'ol') { document.execCommand('insertOrderedList'); tidy(body); }
      else if (cmd === 'quote') {
        var bq = inside('BLOCKQUOTE');
        if (bq) unwrapQuote(bq); else { document.execCommand('formatBlock', false, 'blockquote'); tidy(body); }
      } else if (cmd === 'link') {
        var sel = getSelection(), range = sel.rangeCount ? sel.getRangeAt(0).cloneRange() : null, a = inside('A');
        var url = prompt(a ? 'Link address (leave empty to remove the link):' : 'Link address:', a ? a.getAttribute('href') : 'https://');
        if (url === null) return;
        body.focus();
        if (range) { sel.removeAllRanges(); sel.addRange(range); }
        if (a && !url.trim()) {
          var r = document.createRange(); r.selectNodeContents(a); sel.removeAllRanges(); sel.addRange(r);
          document.execCommand('unlink');
        } else {
          var href = L.safeUrl(url);
          if (!href) return;
          if (a) { a.setAttribute('href', href); }
          else if (sel.isCollapsed) document.execCommand('insertHTML', false, '<a href="' + esc(href) + '">' + esc(url.trim()) + '</a>');
          else document.execCommand('createLink', false, href);
        }
      }
      var s = body.closest('.id-entry'); emptyMarks(s); queue(s.dataset.id); paintTools();
    }
    function unwrapQuote(bq) {
      var frag = document.createDocumentFragment(), p = null;
      Array.prototype.slice.call(bq.childNodes).forEach(function (c) {
        if (c.nodeType === 1 && BLOCK[c.nodeName.toLowerCase()]) { p = null; frag.appendChild(c); return; }
        if (!p) { p = document.createElement('p'); frag.appendChild(p); }
        p.appendChild(c);
      });
      var first = frag.firstChild;
      bq.parentNode.replaceChild(frag, bq);
      if (first) place(first, 0);
    }
    // Markdown-style shortcuts at the start of a line: "# ", "## ", "- ", "* ", "1. ", "> ".
    function shortcut(e) {
      if (e.inputType !== 'insertText' || e.data !== ' ') return;
      var body = e.target, sel = getSelection(); if (!sel.isCollapsed) return;
      var block = blockOf(sel.anchorNode, body);
      if (block && block.nodeName !== 'P' && block.nodeName !== 'DIV') return;
      var r = document.createRange();
      r.setStart(block || body, 0); r.setEnd(sel.anchorNode, sel.anchorOffset);
      var typed = r.toString().replace(/ /g, ' ');
      var cmd = { '# ': 'h2', '## ': 'h3', '- ': 'ul', '* ': 'ul', '1. ': 'ol', '> ': 'quote' }[typed];
      if (!cmd) return;
      sel.removeAllRanges(); sel.addRange(r);
      document.execCommand('delete');
      if (cmd === 'h2' || cmd === 'h3') document.execCommand('formatBlock', false, cmd);
      else if (cmd === 'quote') document.execCommand('formatBlock', false, 'blockquote');
      else document.execCommand(cmd === 'ul' ? 'insertUnorderedList' : 'insertOrderedList');
      tidy(body);
    }
    // Chrome sometimes leaves a new list or quote inside the old paragraph (<p><ul>…</ul></p>).
    // Lift it out and keep the cursor where it was.
    function tidy(body) {
      var sel = getSelection(), an = sel.rangeCount ? sel.anchorNode : null, ao = sel.anchorOffset;
      Array.prototype.slice.call(body.querySelectorAll('p')).forEach(function (p) {
        if (!Array.prototype.some.call(p.children, function (c) { return BLOCK[c.nodeName.toLowerCase()]; })) return;
        var kids = Array.prototype.slice.call(p.childNodes);
        kids.forEach(function (k) {
          if (k.nodeType === 1 && k.nodeName === 'BR' && kids.length > 1) { p.removeChild(k); return; }
          p.parentNode.insertBefore(k, p);
        });
        p.parentNode.removeChild(p);
      });
      if (an && body.contains(an)) { try { place(an, ao); } catch (e) { /* cursor moved */ } }
    }
    tools.addEventListener('mousedown', function (e) { if (e.target.closest('button')) e.preventDefault(); });
    tools.addEventListener('click', function (e) { var b = e.target.closest('button[data-cmd]'); if (b) run(b.dataset.cmd); });
    function paintTools() {
      var on = !!activeBody();
      tools.classList.toggle('idle', !on);
      var st = {
        bold: on && document.queryCommandState('bold'), italic: on && document.queryCommandState('italic'),
        h2: on && !!inside('H2'), h3: on && !!inside('H3'), ul: on && !!inside('UL'), ol: on && !!inside('OL'),
        quote: on && !!inside('BLOCKQUOTE'), link: on && !!inside('A')
      };
      Array.prototype.forEach.call(tools.querySelectorAll('[data-cmd]'), function (b) {
        b.classList.toggle('on', !!st[b.dataset.cmd]); b.setAttribute('aria-pressed', st[b.dataset.cmd] ? 'true' : 'false');
      });
    }
    L.listen(document, 'selectionchange', paintTools);

    /* ---------- new idea, search, outline ---------- */
    function newIdea() {
      if (query) { q.value = ''; query = ''; }
      var idea = S.setIdea(L.uid(), { title: '', html: '', created: Date.now() });
      sync();
      var n = nodes[idea.id];
      if (n) { n.scrollIntoView({ block: 'center', behavior: 'smooth' }); $('.id-title', n).focus(); }
    }
    $('#idNew').addEventListener('click', newIdea);
    q.addEventListener('input', function () { flushAll(); query = q.value.trim().toLowerCase(); sync(); });
    list.addEventListener('click', function (e) {
      var a = e.target.closest('.id-item'); if (!a) return;
      e.preventDefault();
      var n = nodes[a.dataset.id]; if (!n) return;
      n.scrollIntoView({ block: 'start', behavior: 'smooth' });
      list.querySelectorAll('.id-item.on').forEach(function (x) { x.classList.remove('on'); });
      a.classList.add('on');
      side.classList.remove('open'); $('#idToggle').setAttribute('aria-expanded', 'false');
      history.replaceState(null, '', '#idea-' + a.dataset.id);
    });
    $('#idToggle').addEventListener('click', function () {
      var open = side.classList.toggle('open'); this.setAttribute('aria-expanded', open ? 'true' : 'false');
    });

    L.onStore(function (d, why) {
      if (why === 'remote') sync();
      else paintList(S.ideaList(), S.ideaList().filter(matches));
    });
    sync();
    paintTools();
    var h = location.hash.match(/^#idea-([\w-]+)$/);
    if (h && nodes[h[1]]) setTimeout(function () { nodes[h[1]].scrollIntoView({ block: 'start' }); }, 50);
  });
})();
