#!/usr/bin/env bash
# sets up a self-hosted actions runner inside this codespace, used while hosted runners stay queued
# needs the codespaces secret RUNNER_CFG (the copied config.sh line), the token is never printed
# usage: bash scripts/runner.sh        (again later just to restart it)
set -euo pipefail

DIR="$HOME/actions-runner"
REPO_URL="https://github.com/ashrafsyed7/com769-wildframe"

if [ ! -x "$DIR/run.sh" ]; then
  mkdir -p "$DIR" && cd "$DIR"
  ver=$(curl -fsSL https://api.github.com/repos/actions/runner/releases/latest | grep -m1 '"tag_name"' | sed -E 's/.*"v([^"]+)".*/\1/')
  curl -fsSL -o runner.tgz "https://github.com/actions/runner/releases/download/v${ver}/actions-runner-linux-x64-${ver}.tar.gz"
  tar xzf runner.tgz && rm runner.tgz
  echo "runner ${ver} unpacked"
fi
cd "$DIR"

if [ ! -f .runner ]; then
  token=$(printf '%s' "${RUNNER_CFG:-}" | grep -oE -- '--token [A-Za-z0-9]+' | cut -d' ' -f2 || true)
  if [ -z "$token" ]; then
    echo "RUNNER_CFG secret missing or has no token" >&2
    exit 1
  fi
  echo "token found, ${#token} chars"
  ./config.sh --url "$REPO_URL" --token "$token" --name codespace-wildframe \
    --labels wildframe --unattended --replace >/dev/null
  unset token
  echo "runner registered"
fi

# background so the terminal stays free, log kept next to the runner
pgrep -f "Runner.Listener" >/dev/null || nohup ./run.sh >"$DIR/runner.log" 2>&1 &
sleep 5
tail -3 "$DIR/runner.log"
