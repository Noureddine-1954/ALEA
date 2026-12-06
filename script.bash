bash -c '
echo "=== NODE.JS ==="
node --version
npm --version

echo "=== GATEWAY FILES ==="
find gateway -maxdepth 2 -type f \
    -not -path "*/node_modules/*" \
    -not -name ".dev.vars*" \
    -not -name ".env*"

echo "=== DEPLOYMENT GUIDE ==="
cat docs/gateway.md

echo "=== ALEA GATEWAY PROFILE ==="
cat config/profiles/gateway.toml

echo "=== PACKAGE CONFIGURATION ==="
cat gateway/package.json
'