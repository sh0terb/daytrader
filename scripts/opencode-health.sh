#!/usr/bin/env bash
# opencode-health.sh
# Checks Opencode server health + auth status.
# Exits 0 if healthy, 1 if not. Prints issues to stdout.
# Used by: systemd ExecStartPost, HEARTBEAT.md checks, and acp-coding skill.

set -euo pipefail

OPENCODE_SERVER_URL="${OPENCODE_SERVER_URL:-http://localhost:4096}"
ENV_FILE="${HOME}/.openclaw/workspace/.env.opencode-serve"

if [[ -f "$ENV_FILE" ]]; then
  source "$ENV_FILE"
fi

PASS="${OPENCODE_SERVER_PASSWORD:-}"
AUTH_HEADER=""
if [[ -n "$PASS" ]]; then
  AUTH_HEADER="-u opencode:$PASS"
fi

ISSUES=()

# 1. Server reachability
HEALTH=$(curl -sf $AUTH_HEADER "${OPENCODE_SERVER_URL}/global/health" 2>/dev/null) || {
  echo "ERROR: Opencode server not reachable at ${OPENCODE_SERVER_URL}"
  exit 1
}

VERSION=$(echo "$HEALTH" | python3 -c "import sys,json; print(json.load(sys.stdin).get('version','unknown'))" 2>/dev/null)
echo "OK: Opencode server healthy (v${VERSION})"

# 2. Check connected providers
CONNECTED=$(curl -sf $AUTH_HEADER "${OPENCODE_SERVER_URL}/provider" 2>/dev/null | \
  python3 -c "import sys,json; print(','.join(json.load(sys.stdin).get('connected',[])))" 2>/dev/null)

echo "Connected providers: ${CONNECTED}"

# 3. Check required providers are connected
REQUIRED_PROVIDERS=("google" "ollama-cloud")
for provider in "${REQUIRED_PROVIDERS[@]}"; do
  if echo "$CONNECTED" | grep -qw "$provider"; then
    echo "OK: Provider '${provider}' connected"
  else
    ISSUES+=("WARN: Provider '${provider}' not connected — reauth may be required")
  fi
done

# 4. Check git tools are loaded
TOOL_IDS=$(curl -sf $AUTH_HEADER "${OPENCODE_SERVER_URL}/experimental/tool/ids" 2>/dev/null)
for tool in "git_create_branch" "git_commit_changes" "git_push_branch"; do
  if echo "$TOOL_IDS" | grep -q "$tool"; then
    echo "OK: Tool '${tool}' registered"
  else
    ISSUES+=("ERROR: Tool '${tool}' NOT registered — check ~/.config/opencode/tools/git.ts")
  fi
done

# 5. Report issues
if [[ ${#ISSUES[@]} -gt 0 ]]; then
  echo ""
  echo "=== ISSUES DETECTED ==="
  for issue in "${ISSUES[@]}"; do
    echo "  $issue"
  done
  # Warn but don't hard-fail on provider auth issues — they need human reauth
  if printf '%s\n' "${ISSUES[@]}" | grep -q "^ERROR"; then
    exit 1
  fi
fi

echo ""
echo "Health check complete."
exit 0
