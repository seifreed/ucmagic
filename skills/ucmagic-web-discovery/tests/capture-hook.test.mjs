import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import vm from 'node:vm';

const HOOK_PATH = fileURLToPath(new URL('../scripts/capture-hook.js', import.meta.url));
const HOOK_SOURCE = readFileSync(HOOK_PATH, 'utf8');
const SECRET = 'Bearer secret-session-token';
const UC_URL = 'https://api.unknowncyber.com/v2/files/?read_mask=sha1';
const OTHER_URL = 'https://example.org/data';

class FakeFormData {
  constructor(fields) {
    this.fields = new Map(Object.entries(fields));
  }

  keys() {
    return this.fields.keys();
  }
}

class FakeXMLHttpRequest {
  constructor() {
    this.listeners = {};
    this.headers = {};
    this.status = 0;
    this.responseText = '';
  }

  open(method, url) {
    this.opened = { method, url };
  }

  setRequestHeader(name, value) {
    this.headers[name] = value;
  }

  send(body) {
    this.sent = body;
  }

  addEventListener(type, listener) {
    this.listeners[type] = listener;
  }

  finish(status, responseText) {
    this.status = status;
    this.responseText = responseText;
    const listener = this.listeners.loadend;
    if (listener) listener();
  }
}

function fakeFetch(input, init) {
  return Promise.resolve({ status: 201, input, init });
}

function createPage() {
  class PageXHR extends FakeXMLHttpRequest {}
  const sandbox = { XMLHttpRequest: PageXHR, FormData: FakeFormData, fetch: fakeFetch };
  const context = vm.createContext(sandbox);
  const install = () => vm.runInContext(HOOK_SOURCE, context, { filename: HOOK_PATH });
  // The log lives in another realm; copy it so deepStrictEqual compares plain values.
  return { sandbox, install, log: () => JSON.parse(JSON.stringify(sandbox.__ucmagicLog)) };
}

function installedPage() {
  const page = createPage();
  assert.equal(page.install(), 'installed');
  return page;
}

function sendXhr(page, url, body, response = { status: 200, text: 'ok' }) {
  const xhr = new page.sandbox.XMLHttpRequest();
  xhr.open('POST', url, true);
  xhr.setRequestHeader('Authorization', SECRET);
  xhr.send(body);
  xhr.finish(response.status, response.text);
  return xhr;
}

function assertNoHeaders(page) {
  const serialized = JSON.stringify(page.log());
  assert.ok(!serialized.includes(SECRET));
  assert.ok(!serialized.toLowerCase().includes('authorization'));
}

test('installs once and reports a second install', () => {
  const page = createPage();
  assert.equal(page.install(), 'installed');
  assert.deepEqual(page.log(), []);
  assert.equal(page.install(), 'already installed');
});

test('XHR string body is logged truncated to 2000 chars with status and response', () => {
  const page = installedPage();
  const xhr = sendXhr(page, UC_URL, 'a'.repeat(2500), { status: 200, text: 'r'.repeat(400) });
  assert.equal(xhr.sent.length, 2500);
  assert.deepEqual(xhr.opened, { method: 'POST', url: UC_URL });
  assert.equal(page.log().length, 1);
  const [entry] = page.log();
  assert.deepEqual(Object.keys(entry).sort(), ['body', 'method', 'response', 'status', 'url']);
  assert.equal(entry.method, 'POST');
  assert.equal(entry.url, UC_URL);
  assert.equal(entry.body, 'a'.repeat(2000));
  assert.equal(entry.status, 200);
  assert.equal(entry.response, 'r'.repeat(300));
  assertNoHeaders(page);
});

test('XHR FormData body records field names only', () => {
  const page = installedPage();
  sendXhr(page, UC_URL, new FakeFormData({ filedata: 'binary', password: 'infected' }));
  assert.equal(page.log()[0].body, 'filedata,password (multipart)');
  assert.ok(!JSON.stringify(page.log()).includes('infected'));
});

test('XHR without a body records null and empty response text', () => {
  const page = installedPage();
  sendXhr(page, UC_URL, null, { status: 204, text: null });
  sendXhr(page, UC_URL, undefined, { status: 204, text: '' });
  assert.deepEqual(
    page.log().map((entry) => [entry.body, entry.status, entry.response]),
    [
      [null, 204, ''],
      [null, 204, ''],
    ],
  );
});

test('XHR with another object body records its string form truncated to 200 chars', () => {
  const page = installedPage();
  sendXhr(page, UC_URL, { toString: () => 'b'.repeat(250) });
  assert.equal(page.log()[0].body, 'b'.repeat(200));
});

test('XHR to another host is passed through but not logged', () => {
  const page = installedPage();
  const xhr = sendXhr(page, OTHER_URL, 'payload');
  assert.equal(xhr.sent, 'payload');
  assert.equal(xhr.listeners.loadend, undefined);
  assert.deepEqual(page.log(), []);
});

test('XHR sent without open is passed through but not logged', () => {
  const page = installedPage();
  const xhr = new page.sandbox.XMLHttpRequest();
  xhr.send('orphan');
  assert.equal(xhr.sent, 'orphan');
  assert.deepEqual(page.log(), []);
});

test('fetch with a string URL and no init logs a GET with null body', async () => {
  const page = installedPage();
  const response = await page.sandbox.fetch(UC_URL);
  assert.equal(response.status, 201);
  assert.equal(response.input, UC_URL);
  assert.deepEqual(page.log(), [
    { method: 'GET', url: UC_URL, body: null, status: 201, via: 'fetch' },
  ]);
});

test('fetch with init method and string body logs them truncated to 2000 chars', async () => {
  const page = installedPage();
  const init = { method: 'PATCH', body: 'c'.repeat(2100), headers: { Authorization: SECRET } };
  const response = await page.sandbox.fetch(UC_URL, init);
  assert.equal(response.init, init);
  assert.deepEqual(page.log(), [
    { method: 'PATCH', url: UC_URL, body: 'c'.repeat(2000), status: 201, via: 'fetch' },
  ]);
  assertNoHeaders(page);
});

test('fetch with init lacking method and a non-string body logs GET and null body', async () => {
  const page = installedPage();
  await page.sandbox.fetch(UC_URL, { body: new FakeFormData({ file: 'x' }) });
  assert.deepEqual(page.log(), [
    { method: 'GET', url: UC_URL, body: null, status: 201, via: 'fetch' },
  ]);
});

test('fetch with a Request-like input uses its url', async () => {
  const page = installedPage();
  const request = { url: UC_URL, headers: { Authorization: SECRET } };
  const response = await page.sandbox.fetch(request);
  assert.equal(response.input, request);
  assert.deepEqual(page.log(), [
    { method: 'GET', url: UC_URL, body: null, status: 201, via: 'fetch' },
  ]);
  assertNoHeaders(page);
});

test('fetch to another host is passed through but not logged', async () => {
  const page = installedPage();
  const viaString = await page.sandbox.fetch(OTHER_URL, { method: 'POST', body: 'x' });
  const viaRequest = await page.sandbox.fetch({ url: OTHER_URL });
  assert.equal(viaString.status, 201);
  assert.equal(viaRequest.status, 201);
  assert.deepEqual(page.log(), []);
});
