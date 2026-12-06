bash <<'BASH'
set -euo pipefail

MAIN="$HOME/Documents/VS-Project/ALEA"
URL="https://alea-inference.alea-mgsi.workers.dev/v1"

test -f wrangler.toml
test -f "$MAIN/config/profiles/gateway.toml"
test -f "$MAIN/gateway/wrangler.toml"

echo "=== FIXING CLOUDFLARE COMPATIBILITY ==="

python3 - "$MAIN" <<'PY'
from pathlib import Path
import sys

for p in [
    Path("wrangler.toml"),
    Path(sys.argv[1]) / "gateway/wrangler.toml",
]:
    s = p.read_text()
    if "fetch_redirect_error" not in s:
        if "compatibility_flags" in s:
            raise SystemExit(f"Review existing flags: {p}")
        old = 'compatibility_date = "2026-11-01"'
        assert old in s, f"Unexpected configuration: {p}"
        s = s.replace(
            old,
            old + '\ncompatibility_flags = ["fetch_redirect_error"]',
            1,
        )
        p.write_text(s)

print("Compatibility fixed in both repositories.")
PY

echo "=== RESTORING CLEAN WORKER ==="

if [ -f worker.mjs.debug-backup ]; then
    cp worker.mjs.debug-backup worker.mjs
fi

echo "=== TESTING AND DEPLOYING ==="

npm test
npm run build:check
npm exec -- wrangler deploy

echo "=== VERIFYING REAL INFERENCE ==="

curl --fail-with-body -sS --max-time 90 \
    "$URL/chat/completions" \
    -H "Content-Type: application/json" \
    -d '{
        "model":"openai/gpt-oss-120b",
        "messages":[
            {"role":"system","content":"Respond in JSON."},
            {"role":"user","content":"Return {\"answer\":4}."}
        ],
        "response_format":{"type":"json_object"},
        "temperature":0,
        "max_tokens":256,
        "stream":false
    }' | python3 -c '
import json, sys
r = json.load(sys.stdin)
answer = json.loads(r["choices"][0]["message"]["content"])
assert answer["answer"] == 4, answer
print("LIVE INFERENCE PASSED")
'

echo "=== CONFIGURING BOTH REPOSITORIES ==="

python3 - "$MAIN" "$URL" <<'PY'
from pathlib import Path
import sys
import re

for p in [
    Path("../config/profiles/gateway.toml"),
    Path(sys.argv[1]) / "config/profiles/gateway.toml",
]:
    s = p.read_text()
    s, n = re.subn(
        r'^base_url\s*=.*$',
        f'base_url = "{sys.argv[2]}"',
        s,
        flags=re.M,
    )
    assert n == 1, p
    p.write_text(s)
    print("Configured:", p.resolve())
PY

echo "=== LAUNCHING ALEA ==="

cd "$MAIN"
make run
BASH