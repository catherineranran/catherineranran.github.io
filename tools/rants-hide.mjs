#!/usr/bin/env node
// Hide rant entries on exhibition.html from the public.
//
// Hidden entries are removed from the HTML and kept only as AES-GCM ciphertext
// in <script type="application/json" id="hidden-rants">. The 256-bit key lives
// outside the repo in ~/.ranranli-rants-key and is never committed. On Ranran's
// laptop, visiting exhibition.html#unlock=<key> once stores the key in
// localStorage; the page then decrypts the entries and shows them in place.
//
//   node tools/rants-hide.mjs init                  create the key file (once)
//   node tools/rants-hide.mjs hide 14.12.2026 ...   move entries into the ciphertext
//   node tools/rants-hide.mjs unhide 14.12.2026 ... put entries back in public
//   node tools/rants-hide.mjs list                  dates + first words of hidden entries
//   node tools/rants-hide.mjs link                  print the one-time unlock link
//
// A date matches every rant with that date in both rant sections.
// Requires Node 19+ (global Web Crypto). No dependencies.

import { readFileSync, writeFileSync, existsSync, chmodSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const PAGE = process.env.RANTS_PAGE || join(ROOT, 'exhibition.html');
const KEY_FILE = process.env.RANTS_KEY_FILE || join(homedir(), '.ranranli-rants-key');
const SITE = 'https://ranranli.net/exhibition.html';
const SECTIONS = ['post-phd', 'phd'];
const { subtle } = globalThis.crypto;

const b64 = (buf) => Buffer.from(buf).toString('base64url');
const unb64 = (s) => new Uint8Array(Buffer.from(s, 'base64url'));

function die(msg) { console.error(msg); process.exit(1); }

function readKey() {
  if (!existsSync(KEY_FILE)) die(`No key at ${KEY_FILE}. Run: node tools/rants-hide.mjs init`);
  const raw = unb64(readFileSync(KEY_FILE, 'utf8').trim());
  if (raw.length !== 32) die(`${KEY_FILE} is not a 256-bit base64url key`);
  return raw;
}
const importKey = (raw) => subtle.importKey('raw', raw, 'AES-GCM', false, ['encrypt', 'decrypt']);

async function decrypt(blob, raw) {
  if (!blob) return [];
  const pt = await subtle.decrypt({ name: 'AES-GCM', iv: unb64(blob.iv) }, await importKey(raw), unb64(blob.ct))
    .catch(() => die('Could not decrypt the hidden entries: wrong key file?'));
  return JSON.parse(new TextDecoder().decode(pt));
}
async function encrypt(entries, raw) {
  const iv = crypto.getRandomValues(new Uint8Array(12)); // fresh IV on every write
  const ct = await subtle.encrypt({ name: 'AES-GCM', iv }, await importKey(raw), new TextEncoder().encode(JSON.stringify(entries)));
  return { v: 1, alg: 'AES-GCM', iv: b64(iv), ct: b64(ct) };
}

// --- page helpers --------------------------------------------------------
const BLOB_RE = /(<script type="application\/json" id="hidden-rants">)([\s\S]*?)(<\/script>)/;
const ARTICLE_RE = /[ \t]*<article class="exhibition-sticker[^"]*">[\s\S]*?<\/article>\n?/g;

function dateKey(text) {
  const m = /(\d{1,2})\.(\d{1,2})\.(\d{4})/.exec(text || '');
  return m ? Date.UTC(+m[3], +m[2] - 1, +m[1]) : NaN;
}
const dateOf = (html) => (/exhibition-sticker-date">\s*([\d.]+)/.exec(html) || [])[1];

function sectionRange(html, name) {
  const start = html.indexOf(`data-rants="${name}"`);
  if (start < 0) die(`exhibition.html has no section with data-rants="${name}"`);
  const end = html.indexOf('</section>', start);
  return [start, end];
}

function articlesIn(html, name) {
  const [start, end] = sectionRange(html, name);
  const out = [];
  for (const m of html.slice(start, end).matchAll(ARTICLE_RE)) {
    out.push({ html: m[0], at: start + m.index, len: m[0].length });
  }
  return out;
}

function updateCounts(html) {
  for (const name of SECTIONS) {
    const n = articlesIn(html, name).length;
    const [start] = sectionRange(html, name);
    html = html.slice(0, start) + html.slice(start).replace(/<span data-rant-count>\d+<\/span>/, `<span data-rant-count>${n}</span>`);
  }
  return html;
}

function readBlob(html) {
  const m = BLOB_RE.exec(html);
  if (!m) die('exhibition.html has no <script id="hidden-rants"> block');
  const s = m[2].trim();
  return s ? JSON.parse(s) : null;
}
const writeBlob = (html, blob) => html.replace(BLOB_RE, `$1${JSON.stringify(blob)}$3`);

const sortEntries = (entries) => entries.sort((a, b) => (dateKey(b.date) - dateKey(a.date)) || 0);

// --- commands ------------------------------------------------------------
async function init() {
  if (existsSync(KEY_FILE)) return console.log(`Key already exists at ${KEY_FILE} (left untouched).`);
  writeFileSync(KEY_FILE, b64(crypto.getRandomValues(new Uint8Array(32))) + '\n', { mode: 0o600 });
  chmodSync(KEY_FILE, 0o600);
  console.log(`Created ${KEY_FILE} (chmod 600). Back it up somewhere private; without it the hidden entries are lost.`);
}

async function hide(dates) {
  if (!dates.length) die('Usage: hide DD.MM.YYYY [...]');
  const raw = readKey();
  let html = readFileSync(PAGE, 'utf8');
  const entries = await decrypt(readBlob(html), raw);
  const cuts = [];
  for (const section of SECTIONS) {
    for (const a of articlesIn(html, section)) {
      const date = dateOf(a.html);
      if (dates.includes(date)) cuts.push({ ...a, section, date });
    }
  }
  const missing = dates.filter((d) => !cuts.some((c) => c.date === d));
  if (missing.length) die(`No public rant dated ${missing.join(', ')}`);
  for (const c of cuts.sort((a, b) => b.at - a.at)) {
    html = html.slice(0, c.at) + html.slice(c.at + c.len);
    entries.push({ section: c.section, date: c.date, html: c.html.trim() });
  }
  html = updateCounts(writeBlob(html, await encrypt(sortEntries(entries), raw)));
  writeFileSync(PAGE, html);
  console.log(`Hid ${cuts.length} entr${cuts.length === 1 ? 'y' : 'ies'}: ${cuts.map((c) => `${c.date} (${c.section})`).join(', ')}`);
}

async function unhide(dates) {
  if (!dates.length) die('Usage: unhide DD.MM.YYYY [...]');
  const raw = readKey();
  let html = readFileSync(PAGE, 'utf8');
  const entries = await decrypt(readBlob(html), raw);
  const back = entries.filter((e) => dates.includes(e.date));
  if (!back.length) die(`No hidden rant dated ${dates.join(', ')}`);
  for (const e of back) {
    // same rule as the page: before the first non-pinned entry that is older
    const list = articlesIn(html, e.section);
    const key = dateKey(e.date);
    const next = list.find((a) => !/is-pinned/.test(a.html.slice(0, 80)) && dateKey(dateOf(a.html)) < key);
    const indent = '                    ';
    const block = indent + e.html + '\n';
    let at;
    if (next) at = next.at;
    else if (list.length) { const l = list[list.length - 1]; at = l.at + l.len; }
    else { const [s] = sectionRange(html, e.section); at = html.indexOf('\n', html.indexOf('exhibition-sticker-list', s)) + 1; }
    html = html.slice(0, at) + block + html.slice(at);
  }
  const rest = entries.filter((e) => !back.includes(e));
  html = updateCounts(writeBlob(html, await encrypt(rest, raw)));
  writeFileSync(PAGE, html);
  console.log(`Made public again: ${back.map((e) => `${e.date} (${e.section})`).join(', ')}`);
}

async function list() {
  const entries = await decrypt(readBlob(readFileSync(PAGE, 'utf8')), readKey());
  if (!entries.length) return console.log('No hidden entries.');
  for (const e of entries) {
    const text = e.html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').replace(e.date, '').trim();
    console.log(`${e.date}  ${e.section.padEnd(8)}  ${text.slice(0, 70)}`);
  }
}

function link() {
  console.log(`${SITE}#unlock=${b64(readKey())}`);
}

const [cmd, ...args] = process.argv.slice(2);
const commands = { init, hide: () => hide(args), unhide: () => unhide(args), list, link };
if (!commands[cmd]) die(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 17).map((l) => l.replace(/^\/\/ ?/, '')).join('\n'));
await commands[cmd]();
