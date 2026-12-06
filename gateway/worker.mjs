// Keep request routing and quota accounting independent of ALEA's solver.
const MODEL = "openai/gpt-oss-120b";
const UPSTREAM = "https://api.groq.com/openai/v1/chat/completions";
const BODY_BYTES = 64_000;
const RESPONSE_BYTES = 131_072;
const SSE_BYTES = 1_048_576;
const MAX_OUTPUT = 2048;
const LIMIT = {
  clientMinute: 4, clientDay: 24, globalMinute: 12, globalDay: 100,
  globalInputBytes: 2_000_000, globalOutputTokens: 100_000,
};
const HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"};

class TooLarge extends Error {}

function json(body, status = 200, headers = {}) {
  return Response.json(body, {status, headers: {...HEADERS, ...headers}});
}

function error(status, code, message, headers) {
  const type = status === 429 ? "rate_limit_error" :
    status >= 500 ? "server_error" : "invalid_request_error";
  return json({error: {type, code, message}}, status, headers);
}

async function boundedJSON(body, limit) {
  if (!body) throw new SyntaxError();
  const reader = body.getReader();
  const bytes = new Uint8Array(limit);
  let size = 0;
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      if (size + value.byteLength > limit) throw new TooLarge();
      bytes.set(value, size);
      size += value.byteLength;
    }
    return JSON.parse(new TextDecoder("utf-8", {fatal: true}).decode(bytes.subarray(0, size)));
  } finally {
    void reader.cancel().catch(() => {});
  }
}

function outputStream(body, limit) {
  let size = 0;
  return body.pipeThrough(new TransformStream({
    transform(chunk, controller) {
      size += chunk.byteLength;
      if (size > limit) throw new TooLarge();
      controller.enqueue(chunk);
    },
  }));
}

function object(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function validPacket(data) {
  const allowed = ["model", "messages", "stream", "temperature", "max_tokens", "response_format"];
  return object(data) && Object.keys(data).every((key) => allowed.includes(key)) &&
    data.model === MODEL && typeof data.stream === "boolean" &&
    Number.isFinite(data.temperature) && data.temperature >= 0 && data.temperature <= 1 &&
    Number.isInteger(data.max_tokens) && data.max_tokens >= 1 && data.max_tokens <= MAX_OUTPUT &&
    object(data.response_format) && Object.keys(data.response_format).length === 1 &&
    data.response_format.type === "json_object" &&
    Array.isArray(data.messages) && data.messages.length === 2 &&
    data.messages.every((message, i) => object(message) &&
      Object.keys(message).length === 2 && message.role === (i ? "user" : "system") &&
      typeof message.content === "string" && message.content.trim().length > 0);
}

async function providerError(response) {
  const status = response.status;
  if (status === 429) {
    const delay = response.headers.get("Retry-After");
    const headers = /^[0-9]{1,6}$/.test(delay ?? "") ? {"Retry-After": delay} : {};
    void response.body?.cancel().catch(() => {});
    return error(429, "rate_limit_exceeded", "The upstream provider is rate limited.", headers);
  }
  if (status === 401 || status === 403) {
    void response.body?.cancel().catch(() => {});
    return error(503, "gateway_upstream_auth", "The gateway operator must check upstream access.");
  }
  if (status === 400 || status === 422) {
    let code;
    try {
      code = (await boundedJSON(response.body, RESPONSE_BYTES))?.error?.code;
    } catch {
      // Provider error content can include generated text or private request details.
    }
    if (code === "json_validate_failed") {
      return error(status, code, "The provider could not generate matching JSON.");
    }
    if (code === "context_length_exceeded") {
      return error(status, code, "The prompt exceeds the provider context limit.");
    }
    return error(status, "invalid_parameter", "The upstream provider rejected the request.");
  }
  void response.body?.cancel().catch(() => {});
  return error(502, "gateway_upstream_unavailable", "The upstream provider is unavailable.");
}

export default {
  async fetch(request, env) {
    const {pathname, search} = new URL(request.url);
    const models = pathname === "/v1/models" && request.method === "GET";
    const completion = pathname === "/v1/chat/completions" && request.method === "POST";
    if (search || (!models && !completion)) {
      return error(404, "gateway_route", "Unknown gateway route.");
    }
    if (env.ENABLED !== "true" || !env.GROQ_API_KEY) {
      return error(503, "gateway_disabled", "The public ALEA gateway is unavailable.");
    }
    if (models) return json({object: "list", data: [{id: MODEL, object: "model"}]});

    const contentType = request.headers.get("Content-Type");
    if (contentType?.split(";")[0].trim().toLowerCase() !== "application/json") {
      return error(415, "invalid_parameter", "Expected an application/json request.");
    }
    if (Number(request.headers.get("Content-Length")) > BODY_BYTES) {
      return error(413, "context_length_exceeded", "The request exceeds the gateway limit.");
    }
    let data, body, bytes;
    try {
      data = await boundedJSON(request.body, BODY_BYTES);
      if (validPacket(data)) {
        body = JSON.stringify(data);
        bytes = new TextEncoder().encode(body).length;
      }
    } catch (cause) {
      if (cause instanceof TooLarge) {
        return error(413, "context_length_exceeded", "The request exceeds the gateway limit.");
      }
    }
    if (!body || bytes > BODY_BYTES) {
      return error(400, "invalid_parameter", "Invalid model, messages, output mode or budget.");
    }

    // Cloudflare sets this header on public ingress. Never trust X-Forwarded-For.
    const ip = request.headers.get("CF-Connecting-IP");
    if (!ip || ip.length > 64) {
      return error(403, "gateway_client_unavailable", "The gateway cannot identify the client.");
    }
    try {
      const day = Math.floor(Date.now() / 86_400_000);
      const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${day}:${ip}`));
      const client = Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
      const quota = env.QUOTA.get(env.QUOTA.idFromName("public"));
      const admission = await quota.fetch("https://quota/reserve", {
        method: "POST",
        body: JSON.stringify({client, bytes, tokens: data.max_tokens}),
      });
      if (admission.status === 429) return admission;
      if (!admission.ok) throw new Error("Quota reservation failed");
    } catch {
      return error(503, "gateway_quota_unavailable", "The gateway quota service is unavailable.");
    }

    try {
      const response = await fetch(UPSTREAM, {
        method: "POST", body, redirect: "error", signal: AbortSignal.timeout(85_000),
        headers: {"Authorization": `Bearer ${env.GROQ_API_KEY}`, "Content-Type": "application/json"},
      });
      if (!response.ok) return await providerError(response);
      const expected = data.stream ? "text/event-stream" : "application/json";
      const media = response.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase();
      if (media !== expected || !response.body) {
        void response.body?.cancel().catch(() => {});
        return error(502, "gateway_upstream_unavailable", "Unexpected upstream response format.");
      }
      return new Response(outputStream(response.body, data.stream ? SSE_BYTES : RESPONSE_BYTES), {
        headers: {...HEADERS, "Content-Type": expected},
      });
    } catch {
      return error(502, "gateway_upstream_unavailable", "The upstream provider is unavailable.");
    }
  },
};

// A single named Durable Object enforces global limits across Worker isolates.
export class Quota {
  constructor(state) {
    this.storage = state.storage;
    this.sql = state.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS quota (
      key TEXT PRIMARY KEY, day INTEGER NOT NULL, minute INTEGER NOT NULL,
      daily INTEGER NOT NULL, recent INTEGER NOT NULL,
      bytes INTEGER NOT NULL, tokens INTEGER NOT NULL
    )`);
  }

  async fetch(request) {
    const {client, bytes, tokens} = await request.json();
    const now = Date.now();
    const day = Math.floor(now / 86_400_000), minute = Math.floor(now / 60_000);
    const retry = this.storage.transactionSync(() => {
      this.sql.exec("DELETE FROM quota WHERE day != ?", day);
      const read = (key) => this.sql.exec("SELECT * FROM quota WHERE key = ?", key).toArray()[0] ??
        {daily: 0, recent: 0, minute, bytes: 0, tokens: 0};
      const global = read("global"), local = read(client);
      const recent = (row) => row.minute === minute ? row.recent : 0;
      if (global.daily >= LIMIT.globalDay || local.daily >= LIMIT.clientDay ||
          global.bytes + bytes > LIMIT.globalInputBytes ||
          global.tokens + tokens > LIMIT.globalOutputTokens) {
        return Math.ceil(((day + 1) * 86_400_000 - now) / 1000);
      }
      if (recent(global) >= LIMIT.globalMinute || recent(local) >= LIMIT.clientMinute) {
        return Math.ceil(((minute + 1) * 60_000 - now) / 1000);
      }
      for (const [key, row] of [["global", global], [client, local]]) {
        this.sql.exec("INSERT OR REPLACE INTO quota VALUES (?, ?, ?, ?, ?, ?, ?)",
          key, day, minute, row.daily + 1, recent(row) + 1, row.bytes + bytes, row.tokens + tokens);
      }
      return 0;
    });
    if (retry) {
      return error(429, "rate_limit_exceeded", "The ALEA gateway quota is exhausted.",
        {"Retry-After": String(retry)});
    }
    return new Response(null, {status: 204});
  }
}
