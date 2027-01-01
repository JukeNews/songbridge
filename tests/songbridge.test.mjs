// Node built-in test runner: `node --test tests/songbridge.test.mjs`
// No dependencies. Extracts the inline module script from index.html to (1) syntax-check it
// and (2) evaluate its pure helper functions against real inputs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const html = readFileSync(join(root, 'index.html'), 'utf8');
const script = html.match(/<script type="module">([\s\S]*?)<\/script>/)?.[1] ?? '';

/** Return the source text of a top-level `function NAME(...) { ... }` (ends at a `}` in column 0). */
function sourceOfFunction(name) {
  const start = script.indexOf(`\nfunction ${name}(`);
  assert.notEqual(start, -1, `function ${name} not found in index.html`);
  const end = script.indexOf('\n}\n', start);
  assert.notEqual(end, -1, `function ${name} has no closing brace`);
  return script.slice(start + 1, end + 2);
}

function loadFunction(name) {
  // Indirect eval in the global scope: functions reference no outer state.
  return (0, eval)(`(${sourceOfFunction(name)})`);
}

test('inline module script is valid JavaScript', () => {
  assert.ok(script.length > 5000);
  const dir = mkdtempSync(join(tmpdir(), 'songbridge-'));
  const file = join(dir, 'index.mjs');
  writeFileSync(file, script);
  try {
    execFileSync(process.execPath, ['--check', file], { stdio: 'pipe' });
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('PKCE verifier is within the RFC 7636 43-128 character range', () => {
  const generateVerifier = loadFunction('generateVerifier');
  for (let i = 0; i < 25; i++) {
    const v = generateVerifier();
    assert.ok(v.length >= 43 && v.length <= 128, `verifier length ${v.length}`);
    assert.match(v, /^[A-Za-z0-9\-._~]+$/);
  }
  assert.notEqual(generateVerifier(), generateVerifier());
});

test('OAuth state is random, URL-safe and non-trivial', () => {
  const generateOAuthState = loadFunction('generateOAuthState');
  const a = generateOAuthState();
  const b = generateOAuthState();
  assert.notEqual(a, b);
  assert.ok(a.length >= 16);
  assert.match(a, /^[A-Za-z0-9\-_]+$/);
});

test('all three OAuth flows send a state parameter', () => {
  const flows = ['connectSpotify', 'connectSpotifyTarget', 'connectYoutube'];
  for (const fn of flows) {
    const src = script.slice(script.indexOf(`window.${fn} = async function`));
    const body = src.slice(0, src.indexOf('window.location.href'));
    assert.match(body, /sessionStorage\.setItem\('oauth_state'/, `${fn} stores state`);
    assert.match(body, /state:\s*oauthState/, `${fn} sends state`);
  }
  assert.match(script.split('async function handleOAuthCallback() {')[1].split('\n}')[0], /if \(!verifyOAuthState\(params\)/, 'callback verifies state');
});

test('formatDuration formats minutes and seconds', () => {
  const formatDuration = loadFunction('formatDuration');
  assert.equal(formatDuration(0), '0:00');
  assert.equal(formatDuration(61_000), '1:01');
  assert.equal(formatDuration(3_723_000), '62:03');
});

test('escHtml escapes markup characters', () => {
  const escHtml = loadFunction('escHtml');
  assert.equal(escHtml('<img src=x onerror="a&b">'), '&lt;img src=x onerror=&quot;a&amp;b&quot;&gt;');
  assert.equal(escHtml('Plain title'), 'Plain title');
});

test('csvEsc quotes fields and neutralizes formula injection', () => {
  const csvEsc = loadFunction('csvEsc');
  assert.equal(csvEsc('Title'), 'Title');
  assert.equal(csvEsc('Song, Part 2'), '"Song, Part 2"');
  assert.equal(csvEsc('He said "hi"'), '"He said ""hi"""');
  assert.equal(csvEsc('Line\nBreak'), '"Line\nBreak"');
  // Leading apostrophe neutralizes the formula; the field is quoted because it contains quotes.
  assert.equal(csvEsc('=HYPERLINK("http://x")'), `"'=HYPERLINK(""http://x"")"`);
  assert.equal(csvEsc('+1 Track'), "'+1 Track");
  assert.equal(csvEsc('-Track'), "'-Track");
  assert.equal(csvEsc('@mention'), "'@mention");
  assert.equal(csvEsc(null), '');
});

test('checkbox handler no longer double-toggles', () => {
  const input = script.match(/<input[^>]*class="song-cb"[^>]*>/)?.[0] ?? '';
  assert.ok(input.length > 0, 'song checkbox markup present');
  assert.match(input, /onchange="toggleSong\(/, 'checkbox toggles on change, not on click');
  assert.doesNotMatch(input, /onclick="[^"]*toggleSong/, 'click handler must not race the checkbox default action');
});

test('confetti is loaded from a URL that exists and is pinned with SRI', () => {
  const tag = html.match(/<script src="(https:\/\/cdnjs\.cloudflare\.com\/ajax\/libs\/canvas-confetti\/[^"]+)"[^>]*>/)?.[0] ?? '';
  assert.ok(tag.length > 0);
  assert.match(tag, /integrity="sha512-[A-Za-z0-9+/=]+"/);
  assert.match(tag, /crossorigin="anonymous"/);
  assert.match(script, /typeof confetti !== 'function'/, 'showSuccess tolerates a blocked CDN');
});

import { runInNewContext } from 'node:vm';

function sandbox() {
  const box = {
    window: { location: { href: 'http://127.0.0.1:8000/' }, history: { replaceState() {} } },
    URLSearchParams, document: { getElementById: () => ({ style: {}, classList: { remove() {}, add() {} } }) },
    alert: assert.fail,
  };
  runInNewContext(script.replace(/\ninit\(\);\s*$/, '') + `
    Object.assign(globalThis, { state, pickYoutubeMatch, handleOAuthCallback });
    setTransferButtonsDisabled = showEl = setEl = updateSongStatuses = showSuccess =
      hideAllAlerts = sleep = renderSongList = renderFailedList = () => {};
    globalThis.mockFetch = fn => { apiFetch = fn; };
    globalThis.mockRedirect = fn => {
      verifyOAuthState = () => true;
      exchangeYoutubeCode = showYoutubeConnected = loadYoutubeProfile =
        showSpotifyConnected = loadSpotifyProfile = () => {};
      fetchLikedSongs = fn;
    };
  `,box);
  return box;
}

test('Spotify splits saves at 40 and retry stays on Spotify', async () => {
  const b = sandbox();
  const requests = [];
  b.state.spotifyTargetToken = 'fixture';
  b.state.songs = Array.from({length:41}, (_,i) => ({id:String(i),checked:true}));
  b.mockFetch(async (url,options) => {
    requests.push([new URL(url),options.method]);
    if (requests.length === 2) throw new Error('TOKEN_EXPIRED');
  });
  await b.window.transferToSpotify();
  assert.equal(b.state.failedSongs.length,1);
  assert.equal(b.state.isTransferring,false);
  await b.window.retryFailed();
  assert.deepEqual(requests.map(([u,m]) => [u.pathname,m,u.searchParams.get('uris').split(',').length]),
    [40,1,1].map(n=>['/v1/me/library','PUT',n]));
  assert.equal(requests[2][0].searchParams.get('uris'),'spotify:track:40');
  assert.ok(b.state.songs.every(s=>s.checked));
});

test('YouTube callback restores source and reloads songs',async()=>{
  const b=sandbox();
  b.window.location.search='?code=fixture';
  b.sessionStorage={getItem:k=>k==='oauth_pending'?'youtube':'source', removeItem(){}};
  let loaded=false;
  b.mockRedirect(()=>{loaded=b.state.spotifyToken==='source';});
  await b.handleOAuthCallback();
  assert.ok(loaded);
});

test('irrelevant matches and quota errors do not trigger likes', async()=>{
  const b=sandbox();
  const song={title:'Expected',artist:'Artist'};
  b.mockFetch(async()=>({json:async()=>({items:[{id:{videoId:'a'},snippet:{title:'Unrelated',channelTitle:'Official'}}]})}));
  assert.equal(await b.pickYoutubeMatch(song),null);
  b.mockFetch(async()=>{throw new Error('QUOTA_EXCEEDED');});
  b.state.songs=[{...song,checked:true},{...song,checked:true}];
  b.state.youtubeToken='fixture';
  await b.window.transferToYoutube();
  assert.equal(b.state.failedSongs.length,2);
  assert.ok(b.state.songs.every(s=>s.ytStatus==='fail'));
});

test('checking releases is opt-in and only links to newer stable versions', async () => {
  const markers = [...sourceOfFunction('setupUpdates').matchAll(/const current = \[(\d+), (\d+), (\d+)\];/g)];
  assert.equal(markers.length, 1);
  const version = markers[0].slice(1).map(Number);
  const currentTag = 'v' + version.join('.');
  const nextTag = 'v' + [...version.slice(0,2),version[2]+1].join('.');
  const previous = [...version];
  let p = previous.length-1;
  while (p >= 0 && previous[p] === 0) p--;
  assert.ok(p >= 0, 'release version must be greater than zero');
  previous[p]--;
  for (let i=p+1; i<previous.length; i++) previous[i]=0;
  let daily, calls = 0, tag = 'v'+previous.join('.'), draft = false, prerelease = false;
  const toggle = { addEventListener() {} }, link = { hidden: true };
  const setup = new Function('document', 'setInterval', 'fetch', 'localStorage',
    sourceOfFunction('setupUpdates') + '\nsetupUpdates();');
  setup({ getElementById: id => id === 'check-updates' ? toggle : link },
    fn => { daily = fn; }, async () => {
      calls++;
      return { ok: true, json: async () => ({ tag_name: tag, draft, prerelease }) };
    }, { getItem: () => null });
  await daily();
  assert.equal(calls, 0);
  toggle.checked = true;
  await daily();
  assert.equal(link.hidden, true);
  tag = currentTag;
  await daily();
  assert.equal(link.hidden, true);
  tag = nextTag;
  draft = true;
  await daily();
  assert.equal(link.hidden, true);
  draft = false;
  prerelease = true;
  await daily();
  assert.equal(link.hidden, true);
  prerelease = false;
  await daily();
  assert.equal(link.hidden, false);
  assert.equal(link.href, 'https://github.com/JukeNews/songbridge/releases/tag/' + nextTag);
});
