#!/usr/bin/env node
/*
  Add a research idea to Ranran's launch pad (ranranli.net/launch/research-ideas/) without a browser.

  The idea is encrypted on this machine with the launch pad password, exactly as the browser does,
  and saved to the same encrypted vault. Nothing readable leaves this machine. Node 20+ only, no packages.

  Usage (full guide: launch/tools/README.md):
    node launch/tools/add-idea.mjs --title "Title" --text "Markdown text"
    echo "Markdown text" | node launch/tools/add-idea.mjs --title "Title" --by "Agent"
    node launch/tools/add-idea.mjs --title "Title" --file idea.md --at "2026-11-03 14:20"
    node launch/tools/add-idea.mjs --list
    node launch/tools/add-idea.mjs --sync ideas.md --by "Agent"     (the page mirrors the file)
    node launch/tools/add-idea.mjs --delete abc123

  The password is read from, in order:
    1. the LAUNCH_PASSWORD environment variable
    2. the file named by LAUNCH_PASSWORD_FILE
    3. ~/.config/ranranli-launch/password
  It is never taken from the command line and never from a file inside this repository.
*/
import { readFileSync, statSync, realpathSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, dirname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { webcrypto as crypto, randomBytes, createHash } from 'node:crypto';

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(HERE, '..', '..');
const ITER = 310000;               // must match launch.js
const te = new TextEncoder(), td = new TextDecoder();

function die(msg, code = 1) { process.stderr.write('add-idea: ' + msg + '\n'); process.exit(code); }

/* ---------- arguments ---------- */
function parseArgs(argv) {
  const o = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') o.help = true;
    else if (a === '--list') o.list = true;
    else if (a === '--json') o.json = true;
    else if (a === '--dry-run') o.dry = true;
    else if (a === '--html') o.html = true;
    else if (/^--(title|text|file|at|by|id|sync|delete)$/.test(a)) {
      if (i + 1 >= argv.length) die(a + ' needs a value');
      o[a.slice(2)] = argv[++i];
    } else if (/^--(title|text|file|at|by|id|sync|delete)=/.test(a)) {
      const k = a.slice(2, a.indexOf('=')); o[k] = a.slice(a.indexOf('=') + 1);
    } else die('unknown option ' + a + ' (try --help)');
  }
  return o;
}
const HELP = `Add a research idea to the launch pad.

  --title "..."     title of the idea (required unless --list)
  --text "..."      the idea, in Markdown (or read from --file, or from stdin)
  --file path       read the idea from a file
  --html            the text is HTML instead of Markdown
  --at "YYYY-MM-DD HH:MM"  when the idea was written (local time); default: now
  --by "Agent"             shown on the entry as "via Agent"
  --id abc123       fixed id; adding the same id again replaces that entry instead of adding a copy
  --dry-run         show what would be saved, save nothing
  --list            list existing ideas (date, id, title); add --json for JSON
  --sync file.md    make the page mirror the file (use - for stdin); needs --by. Each "## " heading is
                    an entry; an optional <!-- id: ...; at: YYYY-MM-DD HH:MM --> on the next line sets
                    its id and time. Entries with the same --by that are not in the file are removed.
  --delete abc123   remove one entry

Password: LAUNCH_PASSWORD, or the file in LAUNCH_PASSWORD_FILE, or ~/.config/ranranli-launch/password.`;

/* ---------- settings: the public values in launch/assets/config.js ---------- */
function config() {
  const src = readFileSync(join(REPO, 'launch', 'assets', 'config.js'), 'utf8');
  const pick = (k) => { const m = src.match(new RegExp(k + "\\s*:\\s*'([^']+)'")); return m && m[1]; };
  const c = {
    url: process.env.LAUNCH_SUPABASE_URL || pick('supabaseUrl'),
    key: process.env.LAUNCH_SUPABASE_KEY || pick('supabaseKey'),
    vault: process.env.LAUNCH_VAULT_ID || pick('vaultId')
  };
  if (!c.url || !c.key || !c.vault) die('could not read supabaseUrl, supabaseKey and vaultId from launch/assets/config.js');
  return c;
}

/* ---------- the password, from outside the repository ---------- */
function password() {
  if (process.env.LAUNCH_PASSWORD) return process.env.LAUNCH_PASSWORD;
  const file = process.env.LAUNCH_PASSWORD_FILE || join(homedir(), '.config', 'ranranli-launch', 'password');
  let real;
  try { real = realpathSync(file); } catch {
    die('no password. Put it in ' + file + ' (chmod 600) or set LAUNCH_PASSWORD. See launch/tools/README.md.');
  }
  let repoReal = REPO; try { repoReal = realpathSync(REPO); } catch { /* keep */ }
  if (real === repoReal || real.startsWith(repoReal + sep)) die('refusing to read the password from inside the repository (' + real + '). Keep it outside, e.g. ~/.config/ranranli-launch/password.');
  const st = statSync(real);
  if (process.platform !== 'win32' && (st.mode & 0o077)) process.stderr.write('add-idea: warning: ' + file + ' can be read by other users; run: chmod 600 "' + file + '"\n');
  const pw = readFileSync(real, 'utf8').replace(/\r?\n$/, '');
  if (!pw) die('the password file ' + file + ' is empty');
  return pw;
}

/* ---------- crypto: the same scheme as launch/assets/launch.js ---------- */
const hex = (buf) => Buffer.from(buf).toString('hex');
const b64 = (buf) => Buffer.from(buf).toString('base64');
const unb64 = (s) => new Uint8Array(Buffer.from(s, 'base64'));
export async function derive(pw) {
  const base = await crypto.subtle.importKey('raw', te.encode(pw), 'PBKDF2', false, ['deriveBits']);
  const bits = (salt) => crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: te.encode(salt), iterations: ITER }, base, 256);
  const [tok, key] = await Promise.all([bits('ranranli.net/launch|token|v1'), bits('ranranli.net/launch|key|v1')]);
  return { token: hex(tok), key: await crypto.subtle.importKey('raw', key, 'AES-GCM', false, ['encrypt', 'decrypt']) };
}
export async function encrypt(obj, key) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, te.encode(JSON.stringify(obj)));
  return 'v1.' + b64(iv) + '.' + b64(ct);
}
export async function decrypt(blob, key) {
  const p = String(blob).split('.');
  const pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(p[1]) }, key, unb64(p[2]));
  return JSON.parse(td.decode(pt));
}

/* ---------- Supabase ---------- */
async function rpc(c, name, body) {
  const r = await fetch(c.url + '/rest/v1/rpc/' + name, {
    method: 'POST',
    headers: { apikey: c.key, 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(body)
  });
  const t = await r.text();
  const j = t ? JSON.parse(t) : null;
  if (!r.ok) { const e = new Error((j && j.message) || ('request failed (' + r.status + ')')); e.code = j && j.code; throw e; }
  return j;
}
async function load(c, auth) {
  const rows = await rpc(c, 'launch_get', { p_id: c.vault, p_token: auth.token });
  if (!rows || !rows[0]) die('wrong password (or the vault does not exist)');
  return { doc: await decrypt(rows[0].blob, auth.key), rev: rows[0].rev };
}

/* ---------- Markdown to the page's HTML (headings, lists, quotes, bold, italic, links) ---------- */
const escHtml = (s) => String(s).replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
function safeUrl(u) {
  u = String(u || '').trim();
  if (!u) return '';
  if (/^[\w.+-]+@[\w-]+\.[\w.-]+$/.test(u)) return 'mailto:' + u;
  if (!/^[a-z][a-z0-9+.-]*:/i.test(u)) u = 'https://' + u;
  return /^(https?:|mailto:)/i.test(u) ? u : '';
}
function inline(s) {
  const keep = [];
  const stash = (html) => '\u0000' + (keep.push(html) - 1) + '\u0000';
  s = s.replace(/`([^`]+)`/g, (_, x) => stash('<code>' + escHtml(x) + '</code>'));
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, t, u) => { const h = safeUrl(u); return h ? stash('<a href="' + escHtml(h) + '">' + inline(t) + '</a>') : m; });
  s = s.replace(/https?:\/\/[^\s<]+[^\s<.,;:!?)\]'"]/g, (u) => stash('<a href="' + escHtml(u) + '">' + escHtml(u) + '</a>'));
  s = escHtml(s);
  s = s.replace(/\*\*(.+?)\*\*|__(.+?)__/g, (_, a, b) => '<strong>' + (a || b) + '</strong>');
  s = s.replace(/(^|[^*\w])\*(?!\s)(.+?)\*(?!\w)|(^|[^_\w])_(?!\s)(.+?)_(?!\w)/g, (m, p1, a, p2, b) => (p1 || p2 || '') + '<em>' + (a || b) + '</em>');
  return s.replace(/\u0000(\d+)\u0000/g, (_, i) => keep[+i]);
}
export function markdown(md) {
  const lines = String(md || '').replace(/\r/g, '').split('\n');
  const out = [];
  let para = [], list = null, quote = [];
  const endPara = () => { if (para.length) { out.push('<p>' + para.map(inline).join('<br>') + '</p>'); para = []; } };
  const endList = () => { if (list) { out.push('<' + list.tag + '>' + list.items.map((x) => '<li>' + inline(x) + '</li>').join('') + '</' + list.tag + '>'); list = null; } };
  const endQuote = () => { if (quote.length) { out.push('<blockquote>' + markdown(quote.join('\n')) + '</blockquote>'); quote = []; } };
  const endAll = () => { endPara(); endList(); endQuote(); };
  for (const raw of lines) {
    const line = raw.replace(/\s+$/, '');
    let m;
    if (/^\s*>/.test(line)) { endPara(); endList(); quote.push(line.replace(/^\s*>\s?/, '')); continue; }
    endQuote();
    if (!line.trim()) { endPara(); endList(); continue; }
    if ((m = line.match(/^(#{1,6})\s+(.*)$/))) { endAll(); out.push(m[1].length === 1 ? '<h2>' + inline(m[2]) + '</h2>' : '<h3>' + inline(m[2]) + '</h3>'); continue; }
    if ((m = line.match(/^\s*[-*+]\s+(.*)$/))) { endPara(); if (!list || list.tag !== 'ul') { endList(); list = { tag: 'ul', items: [] }; } list.items.push(m[1]); continue; }
    if ((m = line.match(/^\s*\d+[.)]\s+(.*)$/))) { endPara(); if (!list || list.tag !== 'ol') { endList(); list = { tag: 'ol', items: [] }; } list.items.push(m[1]); continue; }
    if (list && /^\s{2,}\S/.test(raw)) { list.items[list.items.length - 1] += ' ' + line.trim(); continue; }
    endList();
    para.push(line.trim());
  }
  endAll();
  return out.join('');
}

/* ---------- when ---------- */
function parseWhen(s, what = '--at') {
  if (!s) return Date.now();
  const m = String(s).trim().match(/^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$/);
  let t;
  if (m) t = new Date(+m[1], +m[2] - 1, +m[3], +(m[4] || 0), +(m[5] || 0), +(m[6] || 0)).getTime();
  else t = Date.parse(s);
  if (!Number.isFinite(t)) die('could not read ' + what + ' "' + s + '"; use YYYY-MM-DD HH:MM (local time)');
  if (t > Date.now() + 86400000) die(what + ' is in the future: ' + s);
  return t;
}
function uid() {
  const a = randomBytes(8); let s = '';
  for (const b of a) s += 'abcdefghijkmnpqrstuvwxyz23456789'[b % 32];
  return s;
}
const stamp = (ms) => { const d = new Date(ms), p = (n) => String(n).padStart(2, '0'); return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()); };

async function readStdin() {
  if (process.stdin.isTTY) return '';
  const chunks = [];
  for await (const ch of process.stdin) chunks.push(ch);
  return Buffer.concat(chunks).toString('utf8');
}

/* ---------- saving ---------- */
// Load the vault, apply a change, save it. If someone saved in between (the browser), load the newer
// version and apply the change again to that, so both are kept. change(doc) returns { write, ... };
// nothing is saved when write is false or on a dry run.
async function commit(c, auth, change, dry) {
  for (let attempt = 0; attempt < 6; attempt++) {
    const { doc, rev } = await load(c, auth);
    doc.ideas = doc.ideas || {};
    const result = change(doc);
    if (dry || !result.write) return result;
    const blob = await encrypt(doc, auth.key);
    let res;
    try { res = await rpc(c, 'launch_put', { p_id: c.vault, p_token: auth.token, p_blob: blob, p_rev: rev }); }
    catch (e) { if (e.code === '28000') die('the password was not accepted'); throw e; }
    if (res > 0) return result;
    await new Promise((r) => setTimeout(r, 400 + Math.random() * 600));
  }
  die('the launch pad kept changing while saving; try again');
}

/* ---------- sync: the page mirrors a Markdown file ---------- */
const cleanBy = (s) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, 60);
const ID_RE = /^[\w-]{4,40}$/;

// A heading's id: lower-case letters, digits, - and _, 4 to 40 characters. Headings that give
// fewer than 4 such characters (for example in another script) get a short hash of the heading.
export function slugify(title) {
  let s = String(title).normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/[^a-z0-9_-]+/g, '-').replace(/-{2,}/g, '-').replace(/^[-_]+|[-_]+$/g, '')
    .slice(0, 40).replace(/[-_]+$/, '');
  if (s.length < 4) s = (s ? s + '-' : 'idea-') + createHash('sha256').update(String(title)).digest('hex').slice(0, 8);
  return s;
}

// Split the file into entries: each "## " heading starts one; text before the first is ignored.
// "## " lines inside ``` or ~~~ code fences do not count.
export function parseEntries(md) {
  const lines = String(md || '').replace(/^﻿/, '').replace(/\r/g, '').split('\n');
  const entries = [];
  let cur = null, fence = null;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    let m;
    if (!fence && (m = line.match(/^##[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$/))) {
      const title = m[1].replace(/\s+/g, ' ').trim();
      if (!title) die('the heading on line ' + (i + 1) + ' has no title');
      cur = { title, line: i + 1, body: [] };
      entries.push(cur);
      const cm = (lines[i + 1] || '').match(/^\s*<!--(.*?)-->\s*$/);
      if (cm) {
        for (const part of cm[1].split(';')) {
          if (!part.trim()) continue;
          const kv = part.match(/^\s*([A-Za-z]+)\s*:\s*(.*?)\s*$/);
          if (!kv || !/^(id|at)$/.test(kv[1])) die('line ' + (i + 2) + ': the comment may only hold "id: ..." and "at: YYYY-MM-DD HH:MM", separated by ";"');
          cur[kv[1]] = kv[2];
        }
        i++;
      }
      continue;
    }
    const f = line.match(/^\s{0,3}(`{3,}|~{3,})/);
    if (f) fence = !fence ? f[1][0] : (f[1][0] === fence ? null : fence);
    if (cur) cur.body.push(line);
  }
  return entries;
}

// Work out (and apply to doc) the changes that make the page match the entries.
export function planSync(doc, entries, by, now = Date.now()) {
  const ideas = doc.ideas;
  const want = [], seen = new Set();
  for (const e of entries) {
    const id = e.id || slugify(e.title);
    if (!ID_RE.test(id)) die('line ' + (e.line + 1) + ': the id may only use letters, digits, - and _ (4 to 40 characters)');
    if (seen.has(id)) die('two entries have the id ' + id + ' (line ' + e.line + '); give one of them its own <!-- id: ... -->');
    seen.add(id);
    const html = markdown(e.body.join('\n').trim());
    if (html.length > 500000) die('the entry on line ' + e.line + ' is too long');
    want.push({ id, title: e.title, html, created: e.at ? parseWhen(e.at, 'the time on line ' + (e.line + 1)) : null });
  }
  const changes = [];
  let unchanged = 0, fresh = 0;
  for (const w of want) {
    const old = ideas[w.id];
    const live = old && !old.del;
    if (live && cleanBy(old.by) !== by) { changes.push({ kind: 'skipped', id: w.id, title: w.title }); continue; }
    let created;
    if (!live) created = w.created != null ? w.created : now - fresh++;   // new entries keep the file's order
    else if (w.created == null || Math.floor(w.created / 60000) === Math.floor(old.created / 60000)) created = old.created;
    else created = w.created;
    if (live && old.title === w.title && old.html === w.html && old.created === created) { unchanged++; continue; }
    ideas[w.id] = { id: w.id, title: w.title, html: w.html, created, by, at: now };
    changes.push({ kind: live ? 'updated' : 'added', id: w.id, title: w.title });
  }
  for (const id of Object.keys(ideas)) {
    const x = ideas[id];
    if (x.del || seen.has(id) || cleanBy(x.by) !== by) continue;
    ideas[id] = Object.assign({}, x, { del: true, at: now });
    changes.push({ kind: 'removed', id, title: x.title || 'Untitled idea' });
  }
  return { write: changes.some((ch) => ch.kind !== 'skipped'), changes, unchanged };
}

function syncReport(r, dry, by) {
  const out = [];
  for (const ch of r.changes) {
    out.push(ch.kind.padEnd(7) + '  ' + ch.id + '  ' + ch.title +
      (ch.kind === 'skipped' ? '  (the page has an entry with this id that is not via ' + by + '; give the heading another id)' : ''));
  }
  const n = (k) => r.changes.filter((ch) => ch.kind === k).length;
  const sum = n('added') + ' added, ' + n('updated') + ' updated, ' + n('removed') + ' removed, ' + r.unchanged + ' unchanged' + (n('skipped') ? ', ' + n('skipped') + ' skipped' : '');
  out.push(dry ? 'Dry run, nothing saved: ' + sum + '.' : (r.write ? 'Synced: ' : 'Already in sync: ') + sum + '.');
  return out.join('\n') + '\n';
}

/* ---------- main ---------- */
async function main() {
  const o = parseArgs(process.argv.slice(2));
  if (o.help) { process.stdout.write(HELP + '\n'); return; }
  const c = config();

  if (o.list) {
    const auth = await derive(password());
    const { doc } = await load(c, auth);
    const ideas = Object.values(doc.ideas || {}).filter((x) => !x.del).sort((a, b) => (b.created || 0) - (a.created || 0));
    if (o.json) process.stdout.write(JSON.stringify(ideas.map((x) => ({ id: x.id, created: new Date(x.created).toISOString(), title: x.title, by: x.by || '' })), null, 2) + '\n');
    else for (const x of ideas) process.stdout.write(stamp(x.created) + '  ' + x.id + '  ' + (x.title || 'Untitled idea') + (x.by ? '  (via ' + x.by + ')' : '') + '\n');
    return;
  }

  if (o.sync != null || o.delete != null) {
    const extra = ['title', 'text', 'file', 'at', 'id', 'html'].filter((k) => o[k] != null);
    if (o.sync != null && o.delete != null) die('use --sync or --delete, not both');
    if (extra.length) die('--' + extra[0] + ' does not go with ' + (o.sync != null ? '--sync' : '--delete'));
  }

  if (o.delete != null) {
    const id = String(o.delete).trim();
    if (!ID_RE.test(id)) die('--delete needs an id (see --list)');
    const auth = await derive(password());
    const r = await commit(c, auth, (doc) => {
      const old = doc.ideas[id];
      if (!old || old.del) return { write: false, missing: true };
      doc.ideas[id] = Object.assign({}, old, { del: true, at: Date.now() });
      return { write: true, title: old.title || 'Untitled idea' };
    }, o.dry);
    if (r.missing) die('there is no entry with id ' + id + ' (see --list)');
    process.stdout.write((o.dry ? 'Dry run, nothing saved: would remove "' : 'Removed "') + r.title + '" (id ' + id + ').\n');
    return;
  }

  if (o.sync != null) {
    const by = cleanBy(o.by);
    if (!by) die('--sync needs --by "Name": only entries with that name are updated or removed');
    const md = o.sync === '-' ? await readStdin() : readFileSync(o.sync, 'utf8');
    const entries = parseEntries(md);
    if (!entries.length) die('the file has no "## " headings, so every entry via ' + by + ' would be removed. Nothing was changed; use --delete to remove entries one by one.');
    const auth = await derive(password());
    const r = await commit(c, auth, (doc) => planSync(doc, entries, by), o.dry);
    process.stdout.write(syncReport(r, o.dry, by));
    return;
  }

  const title = String(o.title || '').replace(/\s+/g, ' ').trim();
  if (!title) die('--title is required (try --help)');
  if (o.id && !ID_RE.test(o.id)) die('--id may only use letters, digits, - and _ (4 to 40 characters)');
  let text = o.text != null ? o.text : o.file ? readFileSync(o.file, 'utf8') : await readStdin();
  text = String(text || '').trim();
  const html = o.html ? text : markdown(text);
  if (html.length > 500000) die('the idea is too long');
  const created = parseWhen(o.at);
  const by = cleanBy(o.by);
  const id = o.id || uid();

  if (o.dry) {
    process.stdout.write(JSON.stringify({ id, title, created: new Date(created).toISOString(), by, html }, null, 2) + '\n');
    return;
  }

  const auth = await derive(password());
  const r = await commit(c, auth, (doc) => {
    const old = doc.ideas[id];
    doc.ideas[id] = Object.assign({ id, title, html, created }, by ? { by } : {}, { at: Date.now() });
    if (old && o.at == null) doc.ideas[id].created = old.created;
    return { write: true, old, created: doc.ideas[id].created };
  });
  process.stdout.write((r.old ? 'Updated' : 'Added') + ' "' + title + '" (' + stamp(r.created) + ', id ' + id + ').\n');
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  main().catch((e) => die(e && e.message ? e.message : String(e)));
}
