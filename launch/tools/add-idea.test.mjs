// Tests for add-idea.mjs against a mock vault (a local stand-in for the two Supabase functions).
// Nothing here talks to the real launch pad. Run: node --test launch/tools/
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { derive, encrypt, decrypt, slugify, parseEntries } from './add-idea.mjs';

const SCRIPT = fileURLToPath(new URL('./add-idea.mjs', import.meta.url));
const PW = 'test-password-not-real';
const T0 = new Date(2026, 9, 1, 9, 0).getTime();   // 2026-10-01 09:00 local
let auth, server, url, vault, puts, onPut;

/* ---------- the mock vault ---------- */
async function setDoc(doc) { vault = { blob: await encrypt(doc, auth.key), rev: (vault ? vault.rev : 0) + 1 }; }
const getDoc = () => decrypt(vault.blob, auth.key);
function send(res, code, body) { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(body)); }

before(async () => {
  auth = await derive(PW);
  server = createServer((req, res) => {
    let body = '';
    req.on('data', (d) => { body += d; });
    req.on('end', async () => {
      const b = JSON.parse(body || '{}');
      if (b.p_id !== 'test-vault' || b.p_token !== auth.token) return send(res, 400, { message: 'not allowed', code: '28000' });
      if (req.url === '/rest/v1/rpc/launch_get') return send(res, 200, [{ blob: vault.blob, rev: vault.rev }]);
      if (req.url === '/rest/v1/rpc/launch_put') {
        puts++;
        if (onPut) { const fn = onPut; onPut = null; await fn(); }
        if (b.p_rev !== vault.rev) return send(res, 200, -vault.rev);
        vault = { blob: b.p_blob, rev: vault.rev + 1 };
        return send(res, 200, vault.rev);
      }
      send(res, 404, { message: 'no such function' });
    });
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  url = 'http://127.0.0.1:' + server.address().port;
});
after(() => server.close());

// Run the script with the mock vault; input goes to stdin.
function run(args, input = '') {
  return new Promise((resolve) => {
    const p = spawn(process.execPath, [SCRIPT, ...args], {
      env: { PATH: process.env.PATH, HOME: '/nonexistent', LAUNCH_SUPABASE_URL: url, LAUNCH_SUPABASE_KEY: 'test-key', LAUNCH_VAULT_ID: 'test-vault', LAUNCH_PASSWORD: PW },
      stdio: ['pipe', 'pipe', 'pipe']
    });
    let out = '', err = '';
    p.stdout.on('data', (d) => { out += d; });
    p.stderr.on('data', (d) => { err += d; });
    p.on('close', (code) => resolve({ code, out, err }));
    p.stdin.end(input);
  });
}
async function fresh(ideas) { vault = null; puts = 0; onPut = null; await setDoc({ v: 1, cards: {}, ideas }); }

const browserIdea = { id: 'k3m9p2qa', title: 'Made in the browser', html: '<p>Typed on the page.</p>', created: T0, edited: T0, at: T0 };
const otherIdea = { id: 'other-entry', title: 'Added by someone else', html: '<p>Other.</p>', created: T0, by: 'Someone else', at: T0 };
const FILE = `# Document title (ignored)

Intro text before the first entry is ignored.

## First example
<!-- id: first-example; at: 2026-11-03 14:20 -->
Some **bold** text.

- one
- two

## Second example
A [link](https://example.com).
`;

test('add: new entries are added with their id, time, author and converted body', async () => {
  await fresh({ [browserIdea.id]: browserIdea, [otherIdea.id]: otherIdea });
  const r = await run(['--sync', '-', '--by', 'Agent'], FILE);
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /^added {4}first-example {2}First example$/m);
  assert.match(r.out, /^added {4}second-example {2}Second example$/m);
  assert.match(r.out, /^Synced: 2 added, 0 updated, 0 removed, 0 unchanged\.$/m);
  const d = await getDoc();
  const a = d.ideas['first-example'], b = d.ideas['second-example'];
  assert.equal(a.title, 'First example');
  assert.equal(a.by, 'Agent');
  assert.equal(a.created, new Date(2026, 10, 3, 14, 20).getTime());
  assert.equal(a.html, '<p>Some <strong>bold</strong> text.</p><ul><li>one</li><li>two</li></ul>');
  assert.ok(!a.html.includes('<!--') && !a.html.includes('id:'), 'the comment is not shown');
  assert.equal(b.html, '<p>A <a href="https://example.com">link</a>.</p>');
  assert.ok(Math.abs(b.created - Date.now()) < 60000, 'no time given: now');
  assert.equal(puts, 1);
  assert.deepEqual(d.ideas[browserIdea.id], browserIdea);
  assert.deepEqual(d.ideas[otherIdea.id], otherIdea);
});

test('unchanged: a second run with the same file saves nothing', async () => {
  await fresh({});
  assert.equal((await run(['--sync', '-', '--by', 'Agent'], FILE)).code, 0);
  const rev = vault.rev, before = await getDoc();
  const r = await run(['--sync', '-', '--by', 'Agent'], FILE);
  assert.equal(r.code, 0, r.err);
  assert.equal(r.out, 'Already in sync: 0 added, 0 updated, 0 removed, 2 unchanged.\n');
  assert.equal(vault.rev, rev, 'not written');
  assert.deepEqual(await getDoc(), before);
});

test('update: a changed body or title replaces the entry and keeps its time', async () => {
  await fresh({});
  await run(['--sync', '-', '--by', 'Agent'], FILE);
  const created = (await getDoc()).ideas['second-example'].created;
  const r = await run(['--sync', '-', '--by', 'Agent'], FILE.replace('A [link](https://example.com).', 'Changed text.').replace('## First example', '## First example, renamed'));
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /^updated {2}first-example {2}First example, renamed$/m);
  assert.match(r.out, /^updated {2}second-example {2}Second example$/m);
  assert.match(r.out, /^Synced: 0 added, 2 updated, 0 removed, 0 unchanged\.$/m);
  const d = await getDoc();
  assert.equal(d.ideas['second-example'].html, '<p>Changed text.</p>');
  assert.equal(d.ideas['second-example'].created, created);
  assert.equal(d.ideas['first-example'].title, 'First example, renamed');
});

test('time change: a new "at" moves the entry; the same minute does not count as a change', async () => {
  await fresh({});
  await run(['--sync', '-', '--by', 'Agent'], FILE);
  let r = await run(['--sync', '-', '--by', 'Agent'], FILE.replace('2026-11-03 14:20', '2026-11-04 08:05'));
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /^updated {2}first-example {2}First example$/m);
  assert.match(r.out, /1 updated, 0 removed, 1 unchanged/);
  assert.equal((await getDoc()).ideas['first-example'].created, new Date(2026, 10, 4, 8, 5).getTime());
  // Pinning the second entry to the minute it already has changes nothing.
  const d = await getDoc(), s = new Date(d.ideas['second-example'].created), p = (n) => String(n).padStart(2, '0');
  const at = s.getFullYear() + '-' + p(s.getMonth() + 1) + '-' + p(s.getDate()) + ' ' + p(s.getHours()) + ':' + p(s.getMinutes());
  r = await run(['--sync', '-', '--by', 'Agent'], FILE.replace('2026-11-03 14:20', '2026-11-04 08:05').replace('## Second example\n', '## Second example\n<!-- at: ' + at + ' -->\n'));
  assert.match(r.out, /^Already in sync: .* 2 unchanged\.$/m);
});

test('remove: entries via the same name that left the file are removed; others stay', async () => {
  await fresh({ [browserIdea.id]: browserIdea, [otherIdea.id]: otherIdea });
  await run(['--sync', '-', '--by', 'Agent'], FILE);
  const r = await run(['--sync', '-', '--by', 'Agent'], FILE.slice(0, FILE.indexOf('## Second example')));
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /^removed {2}second-example {2}Second example$/m);
  assert.match(r.out, /^Synced: 0 added, 0 updated, 1 removed, 1 unchanged\.$/m);
  const d = await getDoc();
  assert.equal(d.ideas['second-example'].del, true);
  assert.ok(!d.ideas['first-example'].del);
  assert.deepEqual(d.ideas[browserIdea.id], browserIdea);
  assert.deepEqual(d.ideas[otherIdea.id], otherIdea);
});

test('browser-made entries are left alone, even when a heading has the same id', async () => {
  await fresh({ [browserIdea.id]: browserIdea, [otherIdea.id]: otherIdea });
  const file = '## Clash\n<!-- id: k3m9p2qa -->\nFrom the file.\n\n## Other clash\n<!-- id: other-entry -->\nAlso from the file.\n';
  const r = await run(['--sync', '-', '--by', 'Agent'], file);
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /^skipped {2}k3m9p2qa {2}Clash {2}\(/m);
  assert.match(r.out, /^skipped {2}other-entry {2}Other clash {2}\(/m);
  assert.match(r.out, /0 added, 0 updated, 0 removed, 0 unchanged, 2 skipped\.$/m);
  assert.equal(puts, 0);
  const d = await getDoc();
  assert.deepEqual(d.ideas[browserIdea.id], browserIdea);
  assert.deepEqual(d.ideas[otherIdea.id], otherIdea);
});

test('a browser edit made during the sync is kept', async () => {
  await fresh({ [browserIdea.id]: browserIdea });
  await run(['--sync', '-', '--by', 'Agent'], FILE);
  puts = 0;
  // Between the sync's read and its save, the browser edits its own entry and adds one.
  onPut = async () => {
    const d = await getDoc(), t = Date.now();
    d.ideas[browserIdea.id] = Object.assign({}, browserIdea, { html: '<p>Edited on the page.</p>', edited: t, at: t });
    d.ideas['n4w8x2yz'] = { id: 'n4w8x2yz', title: 'New on the page', html: '<p>New.</p>', created: t, at: t };
    await setDoc(d);
  };
  const r = await run(['--sync', '-', '--by', 'Agent'], FILE.slice(0, FILE.indexOf('## Second example')).replace('Some **bold** text.\n\n- one\n- two', 'Edited in the file.'));
  assert.equal(r.code, 0, r.err);
  assert.equal(puts, 2, 'the first save was refused, the second went through');
  assert.match(r.out, /^Synced: 0 added, 1 updated, 1 removed, 0 unchanged\.$/m);
  const d = await getDoc();
  assert.equal(d.ideas[browserIdea.id].html, '<p>Edited on the page.</p>');
  assert.equal(d.ideas['n4w8x2yz'].title, 'New on the page');
  assert.equal(d.ideas['first-example'].html, '<p>Edited in the file.</p>');
  assert.equal(d.ideas['second-example'].del, true);
});

test('--dry-run prints the plan and saves nothing', async () => {
  await fresh({});
  const r = await run(['--sync', '-', '--by', 'Agent', '--dry-run'], FILE);
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /^added {4}first-example {2}First example$/m);
  assert.match(r.out, /^Dry run, nothing saved: 2 added, 0 updated, 0 removed, 0 unchanged\.$/m);
  assert.equal(puts, 0);
  assert.deepEqual((await getDoc()).ideas, {});
});

test('--sync refuses without --by, and refuses a file with no entries', async () => {
  await fresh({});
  let r = await run(['--sync', '-'], FILE);
  assert.equal(r.code, 1);
  assert.match(r.err, /--sync needs --by/);
  r = await run(['--sync', '-', '--by', 'Agent'], 'No headings here.\n');
  assert.equal(r.code, 1);
  assert.match(r.err, /no "## " headings/);
  r = await run(['--sync', '-', '--by', 'Agent'], '## One\n\n## One\n');
  assert.equal(r.code, 1);
  assert.match(r.err, /two entries have the id/);
  assert.equal(puts, 0);
});

test('--delete removes one entry, of any author', async () => {
  await fresh({ [browserIdea.id]: browserIdea, [otherIdea.id]: otherIdea });
  let r = await run(['--delete', browserIdea.id]);
  assert.equal(r.code, 0, r.err);
  assert.equal(r.out, 'Removed "Made in the browser" (id k3m9p2qa).\n');
  const d = await getDoc();
  assert.equal(d.ideas[browserIdea.id].del, true);
  assert.deepEqual(d.ideas[otherIdea.id], otherIdea);
  r = await run(['--delete', browserIdea.id]);
  assert.equal(r.code, 1);
  assert.match(r.err, /no entry with id k3m9p2qa/);
});

test('the add path still works', async () => {
  await fresh({});
  const r = await run(['--title', 'Plain add', '--by', 'Agent', '--id', 'plain-add', '--at', '2026-11-01 10:00'], 'Body text.');
  assert.equal(r.code, 0, r.err);
  assert.equal(r.out, 'Added "Plain add" (2026-11-01 10:00, id plain-add).\n');
  assert.equal((await getDoc()).ideas['plain-add'].html, '<p>Body text.</p>');
});

test('slugs and parsing', () => {
  assert.equal(slugify('Café Example: Part 2!'), 'cafe-example-part-2');
  assert.match(slugify('日本'), /^idea-[0-9a-f]{8}$/);
  assert.match(slugify('AB'), /^ab-[0-9a-f]{8}$/);
  assert.ok(slugify('x'.repeat(80)).length <= 40);
  const e = parseEntries('## A title\n```\n## not a heading\n```\n## Second\n<!-- at: 2026-11-03 14:20 -->\ntext\n');
  assert.equal(e.length, 2);
  assert.equal(e[1].at, '2026-11-03 14:20');
  assert.deepEqual(e[1].body, ['text', '']);
});
