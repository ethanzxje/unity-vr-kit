#!/usr/bin/env bash
# Stop: do not let the agent finish with C#/shader/asmdef changes that verify.sh has not passed.
# Blocks once; if Claude stops again (stop_hook_active) it is let through so it can report a blocker
# (Editor closed, needs the user's decision, ...).
set -uo pipefail
IN="$(cat)"
[[ "$(jq -r '.stop_hook_active // false' <<<"$IN")" == "true" ]] && exit 0
KIT="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
FP="$(CLAUDE_PROJECT_DIR="$ROOT" "$KIT/hooks/fingerprint.sh")"
[[ "$FP" == "clean" ]] && exit 0
STAMP="$(cat "$ROOT/.claude/state/verify.stamp" 2>/dev/null || true)"
[[ "$FP" == "$STAMP" ]] && exit 0
echo "Code/asset sources changed since the last passing verify. Run $KIT/skills/unity-verify/scripts/verify.sh and fix until it prints 'VERIFY OK' (CLAUDE.md: report done only then). If you cannot (Editor closed, waiting for the user), say so explicitly in your reply — do not claim the work is done." >&2
exit 2
