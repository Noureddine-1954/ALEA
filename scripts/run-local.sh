#!/bin/sh
# Bootstrap the local launcher even when uv and Python are absent.
set -eu

fail() {
    printf 'ALEA: %s\n' "$*" >&2
    exit 1
}

offline=${LOCAL_OFFLINE:-0}
case "$offline" in 0|1) ;; *) fail 'LOCAL_OFFLINE must be 0 or 1.' ;; esac

cache="$PWD/.cache/local"
uv_dir="$cache/uv-0.11.13"
uv=$(command -v uv || true)
if [ -x "$uv_dir/uv" ]; then
    uv="$uv_dir/uv"
elif [ -z "$uv" ]; then
    [ "$offline" = 0 ] || fail 'uv is missing. Run once with network access.'
    version=0.11.13
    installer_hash=48cd5aca5d5671a3b3d5f61538cc8622e4434af63319115159990d8b0dd02416
    url="https://releases.astral.sh/github/uv/releases/download/$version/uv-installer.sh"
    mkdir -p "$uv_dir"
    installer=$(mktemp "$uv_dir/installer.XXXXXX")
    trap 'rm -f "$installer"' EXIT
    printf '%s\n' 'Installing uv for this checkout…' >&2
    if command -v curl >/dev/null 2>&1; then
        curl --proto '=https' --fail --silent --show-error --location \
            --retry 2 --connect-timeout 15 --output "$installer" "$url"
    elif command -v wget >/dev/null 2>&1; then
        wget --https-only --timeout=30 --tries=3 -O "$installer" "$url"
    else
        fail 'Install curl or wget to download uv.'
    fi
    if command -v sha256sum >/dev/null 2>&1; then
        digest=$(sha256sum < "$installer")
    else
        digest=$(shasum -a 256 < "$installer")
    fi
    [ "${digest%% *}" = "$installer_hash" ] || fail 'uv installer checksum mismatch.'
    UV_UNMANAGED_INSTALL="$uv_dir" sh "$installer"
    rm -f "$installer"
    trap - EXIT
    uv="$uv_dir/uv"
fi

export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-$cache/venv}"
export UV_PYTHON_INSTALL_DIR="${UV_PYTHON_INSTALL_DIR:-$cache/python}"
if ! sync_output=$("$uv" sync --quiet --locked --offline --python 3.14 --extra visualization 2>&1); then
    if [ "$offline" = 1 ]; then
        printf '%s\n' "$sync_output" >&2
        fail 'The Python environment is incomplete. Run once with network access.'
    fi
    printf '%s\n' 'Preparing Python and the locked ALEA dependencies…' >&2
    "$uv" sync --locked --python 3.14 --extra visualization
fi

if [ "$offline" = 0 ]; then
    set -- --provision-local "$@"
fi
exec "$uv" run --no-sync --offline --python 3.14 python -m alea.evaluation.workspace \
    --local --set model.id "${OLLAMA_MODEL:-qwen3.5:4b}" "$@"
