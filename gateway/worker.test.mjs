import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import test from "node:test";
import worker, {Quota} from "./worker.mjs";

const NOW = Date.UTC(2026, 11, 6, 10, 30, 1);
const LOCAL = "https://gateway.example";
const PACKET = {
  model: "openai/gpt-oss-120b",
  messages: [{role: "system", content: "Return JSON."}, {role: "user", content: "A question"}],
  response_format: {type: "json_object"},
  stream: false, temperature: 0, max_tokens: 200,
};

export function environment() {
  const db = new DatabaseSync(":memory:");
  const quota = new Quota({storage: {
    sql: {exec: (statement, ...args) => {
      const rows = db.prepare(statement).all(...args);
      return {toArray: () => rows};
    }},
    transactionSync: (action) => {
      db.exec("BEGIN");
      try {
        const result = action();
        db.exec("COMMIT");
        return result;
      } catch (error) {
        db.exec("ROLLBACK");
        throw error;
      }
    },
  }});
  return {
    ENABLED: "true", GROQ_API_KEY: "synthetic-server-secret",
    QUOTA: {idFromName: (id) => id, get: () => ({fetch: (url, init) => quota.fetch(new Request(url, init))})},
  };
}

function request(packet = PACKET, ip = "192.0.2.1") {
  return new Request(LOCAL + "/v1/chat/completions", {
    method: "POST", body: JSON.stringify(packet),
    headers: {"Content-Type": "application/json", "CF-Connecting-IP": ip,
      "Authorization": "Bearer synthetic-client-secret"},
  });
}

test("disabled and invalid routes never call upstream", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", () => {throw new Error("Unexpected fetch");});
  const config = environment();
  assert.equal((await worker.fetch(request(), {...config, ENABLED: "false"})).status, 503);
  assert.equal((await worker.fetch(request(), {...config, GROQ_API_KEY: ""})).status, 503);
  for (const path of ["/v1/embeddings", "/v1/models?foo=bar", "/admin"]) {
    assert.equal((await worker.fetch(new Request(LOCAL + path), config)).status, 404);
  }
  const discovery = await worker.fetch(new Request(LOCAL + "/v1/models"), config);
  assert.deepEqual((await discovery.json()).data.map((r) => r.id), [PACKET.model]);
  for (const configChange of [{model: "unknown"}, {max_tokens: 2049}, {max_tokens: 0},
    {response_format: {type: "text"}}, {tools: []}, {messages: [{role: "assistant", content: "x"}]}]) {
    assert.equal((await worker.fetch(request({...PACKET, ...configChange}), config)).status, 400);
  }
  const overlong = new ReadableStream({
    start(controller) {
      controller.enqueue(new Uint8Array(32_001));
      controller.enqueue(new Uint8Array(32_001));
      controller.close();
    },
  });
  const large = await worker.fetch(new Request(LOCAL + "/v1/chat/completions", {
    method: "POST", body: overlong, duplex: "half",
    headers: {"Content-Type": "application/json", "CF-Connecting-IP": "192.0.2.1"},
  }), config);
  assert.equal(large.status, 413);
  assert.equal(fetch.mock.callCount(), 0);
});

test("forwards only allowed JSON and preserves streaming", async (t) => {
  const sse = 'data: {"choices":[{"delta":{"content":"{}"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n';
  t.mock.method(globalThis, "fetch", async (url, init) => {
    assert.equal(url, "https://api.groq.com/openai/v1/chat/completions");
    assert.equal(init.redirect, "error");
    assert.equal(init.headers.Authorization, "Bearer synthetic-server-secret");
    assert.equal(init.headers["CF-Connecting-IP"], undefined);
    const sent = JSON.parse(init.body);
    assert.deepEqual(sent, {...PACKET, stream: sent.stream});
    return sent.stream ? new Response(sse, {headers: {"Content-Type": "text/event-stream"}})
      : Response.json({choices: [{message: {content: "{}"}}]});
  });
  const config = environment();
  assert.equal((await worker.fetch(request(), config)).status, 200);
  const stream = await worker.fetch(request({...PACKET, stream: true}), config);
  assert.equal(stream.headers.get("Content-Type"), "text/event-stream");
  assert.equal(await stream.text(), sse);
});

test("sanitizes errors and does not expose authentication or generated content", async (t) => {
  const config = environment();
  let fake;
  t.mock.method(globalThis, "fetch", async () => fake);
  for (const [source, expected, code] of [
    [401, 503, "gateway_upstream_auth"], [429, 429, "rate_limit_exceeded"],
    [400, 400, "json_validate_failed"], [500, 502, "gateway_upstream_unavailable"],
  ]) {
    fake = Response.json({error: {
      code: "json_validate_failed", failed_generation: "synthetic-private-text",
      message: "synthetic-server-secret",
    }}, {status: source, headers: {"Retry-After": "17", "Set-Cookie": "secret=test"}});
    const response = await worker.fetch(request(), config);
    assert.equal(response.status, expected);
    assert.equal(response.headers.get("Set-Cookie"), null);
    if (expected === 429) assert.equal(response.headers.get("Retry-After"), "17");
    const raw = await response.text();
    assert.doesNotMatch(raw, /synthetic/);
    assert.equal(JSON.parse(raw).error.code, code);
  }
});

test("enforces shared global and per-client limits before upstream dispatch", async (t) => {
  t.mock.method(Date, "now", () => NOW);
  const upstream = t.mock.method(globalThis, "fetch", async () => Response.json({ok: true}));
  const config = environment();
  const results = await Promise.all(Array.from({length: 6}, () => worker.fetch(request(), config)));
  assert.equal(results.filter((r) => r.ok).length, 4);
  for (let i = 0; i < 9; i++) {
    const response = await worker.fetch(request(PACKET, `198.51.100.${i}`), config);
    assert.equal(response.status, i < 8 ? 200 : 429);
  }
  assert.equal(upstream.mock.callCount(), 12);
});

test("reserves output budget across clients and resets the UTC day", async (t) => {
  let now = NOW;
  t.mock.method(Date, "now", () => now);
  const config = environment();
  const upstream = t.mock.method(globalThis, "fetch", async () => Response.json({ok: true}));
  for (let i = 0; i < 49; i++) {
    now += 60_000;
    const response = await worker.fetch(request({...PACKET, max_tokens: 2048}, `198.51.100.${i}`), config);
    assert.equal(response.status, i < 48 ? 200 : 429);
  }
  assert.equal(upstream.mock.callCount(), 48);
  now += 86_400_000;
  assert.equal((await worker.fetch(request(), config)).status, 200);
});

test("caps successful upstream response bytes", async (t) => {
  t.mock.method(globalThis, "fetch", async () => Response.json({oversized: "x".repeat(140_000)}));
  const response = await worker.fetch(request(), environment());
  await assert.rejects(response.text());
});
