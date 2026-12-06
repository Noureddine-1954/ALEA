=== NODE.JS ===
=== GATEWAY FILES ===
gateway/wrangler.toml
gateway/worker.mjs
gateway/worker.test.mjs
gateway/package.json
gateway/package-lock.json
=== DEPLOYMENT GUIDE ===
# ALEA public inference gateway

`make run` prepares the locked Python environment and opens the local web
workspace. On a new installation it selects the public `gateway` profile.
Existing profile preferences, `ALEA_PROFILE` and explicit `--profile`
continue to take precedence. The gateway profile does not read or send a
client credential.

**Deployment status.** No authorized Cloudflare account, fresh Groq
deployment secret or verified Worker URL was available during implementation.
The release endpoint in `config/profiles/gateway.toml` is empty and the
profile returns an actionable unavailable message. To use a separately
authorized deployment before the maintainer publishes the URL:

```sh
make run ARGS='--set model.base_url https://YOUR_WORKER_HOST/v1'
```

The Worker and Groq receive prompts, including allowed course excerpts and
relevant conversation context when those resources are enabled. Only public
or authorized material may be sent through the hosted profile. Retrieval,
mathematical execution, validation, rendering, history storage and scientific
scoring run locally. `make run ARGS='--profile mock'` explicitly launches the
scripted offline mode. Advanced users can run `make configure` and select a
direct provider with their own separately authorized credentials.

## Operator deployment

1. Confirm authorization for the Cloudflare account, Groq account and
   anonymous shared traffic. Verify both accounts’ plans and quotas before
   deploying. The caps below bound inference usage but do not impose an
   account-level spending limit. Follow the official
   [Durable Objects pricing and limits](https://developers.cloudflare.com/durable-objects/platform/pricing/)
   and [Worker limits](https://developers.cloudflare.com/workers/platform/limits/).
2. From `gateway/` with Node 24 installed, run `npm ci --no-audit`.
   Run `npm test` and `npm run build:check` before deployment.
   With the authorized Cloudflare account selected, `npm exec -- wrangler deploy` provisions
   the Worker with the emergency switch off. The migration uses a
   [SQLite-backed Durable Object](https://developers.cloudflare.com/durable-objects/reference/durable-objects-migrations/).
3. Obtain a newly issued Groq key. Run `npm exec -- wrangler secret put GROQ_API_KEY`
   from `gateway/` and paste it at the hidden prompt. This key belongs
   exclusively in the Worker’s deployment secrets. Keep keys out of
   Wrangler variables, client settings, commits and shell command arguments.
   Revoke previously exposed keys.
   [Cloudflare Worker secrets](https://developers.cloudflare.com/workers/configuration/secrets/)
4. Set `ENABLED = "true"` in the authorized deployment configuration and
   run `npm exec -- wrangler deploy` to deploy the enabled Worker. Read the actual HTTPS URL reported by
   Wrangler. For release, set `base_url` in `config/profiles/gateway.toml`
   to that verified URL with `/v1` appended. A model-list response advertises
   the gateway allowlist and does not test Groq authentication.
5. From a new credential-free checkout, run `make run` and send unfamiliar
   exercises including a multi-question exercise in the browser. Confirm
   streaming, exact results, partial-result handling and diagnostics.
   Run `make doctor` and compare the live mathematical results against an
   independent derivation. Confirm an offline mock session separately.

## Policy and maintenance

- Public routes are `GET /v1/models` and `POST /v1/chat/completions`. The
  Worker forwards completions only to Groq’s fixed HTTPS endpoint with
  redirects disabled, and allows only `openai/gpt-oss-120b`.
- A request must be JSON with a system message and a user message. It
  uses `response_format: {"type": "json_object"}` and either JSON or SSE
  transport. The Worker rejects unsupported parameters, requests above
  64,000 bytes and requests for more than 2,048 output tokens. The client
  retains bounded correction and validates returned plans locally. The
  upstream deadline is 85 seconds. Response caps are 128 KiB for JSON
  and 1 MiB for SSE.
- One transaction in the named Durable Object reserves capacity before
  sending to Groq. Fixed windows cap each connecting IP at 4 calls per
  minute and 24 per UTC day. Deployment-wide limits are 12 calls per
  minute and 100 calls per UTC day, with additional daily reservations of
  2,000,000 serialized input bytes and 100,000 requested output tokens.
  Failures and cancellations keep their reservation. The quota fails closed.
- Only daily hashed connecting IPs and counters are kept in quota storage.
  Expired rows are cleared on the next reservation. The gateway does not
  log prompts, completions, credentials or provider error bodies. Shared IPs
  share a client allowance. The global caps still apply to distributed traffic.
  The gateway itself and the upstream provider remain subject to their
  respective network and platform policies.
- A quota denial returns HTTP 429 and a bounded-window retry hint.
  Authentication errors at Groq become an operator-facing HTTP 503 code.
  Provider JSON-generation rejections retain the safe correction code, and
  upstream unavailability returns HTTP 502 without upstream error content.
- To stop admission, set `ENABLED = "false"` and redeploy, or remove the
  Worker route. Revoke the upstream key for an immediate provider-side
  cutoff. Monitor quota, repeated provider failures and account usage.
  Existing requests may finish when only the switch is turned off.

Run `node gateway/worker.test.mjs` with Node 24 from the repository root
to exercise the Worker with a synthetic upstream and real local SQLite quota
transactions. This is separate from deployment and real inference validation.

For a credential-free live development replay after setting the verified URL:

```sh
uv run --locked --offline --extra visualization python scripts/conversation_regression.py   --profile gateway --allow-network --case urn_fresh --case cards
```

Review the results independently using the [reference derivations](benchmark.md#conversational-development-replay).
Run larger scientific campaigns on separately authorized capacity within
its own limits. The anonymous endpoint is intentionally sized for individual
questions and small demonstrations.
=== ALEA GATEWAY PROFILE ===
[model]
backend = "openai_compatible"
id = "openai/gpt-oss-120b"
# Fill in the verified public Worker origin plus /v1 after deployment.
base_url = ""
api_key_env = ""
context_window = 131072
max_output_tokens = 2048
structured_output = "json_object"
temperature = 0.0
send_seed = false
stream_conversation = true
max_prompt_bytes = 64000
max_http_response_bytes = 1048576
request_timeout_seconds = 90
billable = false

[remote]
allow_network = true
allow_paid_requests = false

[rag]
max_candidate_tools = 12
context_token_budget = 2400
=== PACKAGE CONFIGURATION ===
{
  "name": "alea-gateway",
  "private": true,
  "engines": {"node": ">=24"},
  "scripts": {
    "test": "node worker.test.mjs",
    "build:check": "wrangler deploy --dry-run --outdir .wrangler/build"
  },
  "devDependencies": {"wrangler": "4.171.0"}
}
