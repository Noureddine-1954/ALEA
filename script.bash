bash <<'BASH'
export GROQ_API_KEY="$(cat "$HOME/.config/alea/groq.key")"

uv run --locked --offline alea solve \
    --profile groq \
    --set remote.allow_network true \
    --set reasoning.observe true \
    --set agent.max_model_calls 2 \
    --set agent.max_retries 1 \
    "Une urne contient 7 boules rouges et 5 boules bleues. On tire simultanément 4 boules. Quelle est la probabilité d'obtenir exactement 3 boules rouges ?"
BASH