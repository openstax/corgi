#!/bin/bash

# Exit with non-zero status if a simple command fails, even with piping
# https://stackoverflow.com/a/4346420/1664216

set -euo pipefail

# Script to run on the deployed server when the code has been
# updated (or on first deployment)

here="$(cd "$(dirname "$0")" && pwd)"
repo_root="$(cd "$here/.." && pwd)"
backend_path="$repo_root/backend"
app_path="$backend_path/app"

cd "$app_path"

# Created during uv setup in ansible
if [[ ! -r "$HOME/uv-init" ]]; then
    echo "uv is not provisioned on this host; deploy a uv-enabled AMI first" >&2
    exit 1
fi
source "$HOME/uv-init"

expected_uv_version="$(< .uv-version)"
actual_uv_version="$(uv --version | awk '{print $2}')"
if [[ "$actual_uv_version" != "$expected_uv_version" ]]; then
    echo "Expected uv $expected_uv_version, found $actual_uv_version" >&2
    exit 1
fi

# Keep host-installed command line tools out of the app environment.
export UV_TOOL_BIN_DIR="$HOME/.local/bin"
export PATH="$UV_TOOL_BIN_DIR:$PATH"

# Sync an app-specific production environment from the committed lockfile.
UV_PROJECT_ENVIRONMENT="$app_path/.venv" uv sync --project "$app_path" --locked --no-dev

# Required by install_secrets.sh. yq also requires the OS jq executable.
uv tool install --python "$app_path/.venv/bin/python" --upgrade 'yq==3.4.3'

echo "Oll Korrect" >&2
