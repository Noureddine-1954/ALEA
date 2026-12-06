bash -c '
set -o pipefail

for ((attempt=1; attempt<=100; attempt++)); do
    echo "=== Attempt $attempt/100 ==="

    if env -u VIRTUAL_ENV make moulinette-resume \
        MOULINETTE_SIZE=100 \
        MOULINETTE_PROFILE=groq \
        AUTHORIZE=1 2>&1 | tee moulinette-attempt.log
    then
        echo "=== EVALUATION COMPLETED ==="
        exit 0
    fi

    if grep -q "HTTP 429" moulinette-attempt.log; then
        echo "Rate limit reached. Waiting 60 seconds..."
        sleep 60
    else
        echo "Unexpected error. Stopping."
        exit 1
    fi
done

echo "Retry budget exhausted. Checkpoint preserved."
exit 1
'