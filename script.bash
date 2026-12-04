bash <<'BASH'
set -e

export GROQ_API_KEY="$(cat "$HOME/.config/alea/groq.key")"
export ALEA_REMOTE__ALLOW_NETWORK=true

uv run --locked --offline alea check-config --profile groq

uv run --locked --offline python - <<'PY'
import http.client
from time import monotonic, sleep

from alea.agent.http_provider import ChatProvider
from alea.agent.provider import ProviderError
from alea.cli import main

original_request = ChatProvider._request
original_complete = ChatProvider.complete
original_response = http.client.HTTPConnection.getresponse

retry_after = 15.0

def getresponse(self, *args, **kwargs):
    global retry_after

    response = original_response(self, *args, **kwargs)

    if response.status == 429:
        try:
            retry_after = max(
                1.0,
                float(response.getheader("Retry-After")),
            )
        except (TypeError, ValueError):
            retry_after = 15.0

    return response

http.client.HTTPConnection.getresponse = getresponse

def request(self, method, resource, timeout, body=None):
    deadline = monotonic() + timeout

    for attempt in range(5):
        remaining = deadline - monotonic()

        if remaining <= 0:
            raise ProviderError("Request deadline exceeded")

        try:
            return original_request(
                self, method, resource, remaining, body
            )
        except ProviderError as exc:
            if "HTTP 429" not in str(exc) or attempt == 4:
                raise

            delay = retry_after + 2

            if delay >= deadline - monotonic():
                raise

            print(f"Rate limit: retry after {delay:.1f}s")
            sleep(delay)

ChatProvider._request = request

def complete(self, *args, **kwargs):
    started = monotonic()
    try:
        result = original_complete(self, *args, **kwargs)
        print("RAW RESPONSE:", result)
        return result
    finally:
        print(f"Inference: {monotonic()-started:.3f}s")
        if self.calls:
            print("Usage:", self.calls[-1])

ChatProvider.complete = complete

questions = [
    (
        "COMBINATION",
        "Combien de groupes de 4 étudiants peut-on former parmi 12 étudiants ?",
        "495",
    ),
    (
        "CONDITIONAL",
        "P(A∩B)=1/5, P(B)=1/2. Calculer P(A|B).",
        "2/5",
    ),
    (
        "BINOMIAL",
        "On lance une pièce équilibrée 5 fois indépendamment. Quelle est la probabilité de faire exactement 3 faces ?",
        "5/16",
    ),
    (
        "EXPECTATION",
        "Un jeu coûte 10 MAD et verse 40 MAD uniquement si on obtient un six avec un dé équilibré. Calculer l'espérance du gain net.",
        "-10/3",
    ),
    (
        "NORMAL",
        "X suit une loi normale de moyenne 100 et d'écart type 15. Calculer P(85 <= X <= 115).",
        "approximately 0.682689492",
    ),
    (
        "BAYES",
        "Une maladie touche 1% de la population. Un test est positif chez 99% des malades et 5% des non-malades. Quelle est la probabilité d'être malade sachant que le test est positif ?",
        "1/6",
    ),
]

def run(name, question, expected, flags):
    print("\n" + "=" * 65)
    print("TEST:", name)
    print("QUESTION:", question)
    print("EXPECTED:", expected)
    print("=" * 65)

    started = monotonic()

    try:
        code = main([
            "solve",
            "--profile", "groq",
            "--trace",
            "--set", "agent.max_model_calls", "2",
            "--set", "agent.max_retries", "1",
            *flags,
            question,
        ])
        print("Exit code:", code)
    except Exception as exc:
        print(type(exc).__name__, str(exc))

    print(f"Total: {monotonic()-started:.3f}s")
    sleep(3)

print("========== 1. VERIFIED MATHEMATICAL SOLVER ==========")

for name, question, expected in questions:
    run(name, question, expected, [])

print("\n========== 2. RESOURCE ABLATION ==========")

for name, question, expected in [questions[0], questions[1]]:
    for mode, flags in [
        ("A - LLM ONLY", ["--no-rag", "--no-tools"]),
        ("B - LLM + RAG", ["--no-tools"]),
        ("C - LLM + TOOLS", ["--no-rag"]),
        ("D - LLM + RAG + TOOLS", []),
    ]:
        run(
            f"{name}: {mode}",
            question,
            expected,
            ["--policy", "experimental", *flags],
        )

print("\n========== END OF INFERENCE TESTS ==========")
PY

echo "========== 3. GIT STATUS =========="
git diff --stat
git status --short

BASH