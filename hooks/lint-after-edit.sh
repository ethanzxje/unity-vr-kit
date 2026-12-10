#!/usr/bin/env bash
# PostToolUse (Edit|Write): run the lint (profile LINT, default the kit's tools/lint/lint.py) on the edited C#/shader/asmdef file and feed findings back.
# Errors → exit 2 (Claude must fix them); warnings only → additionalContext.
set -uo pipefail
IN="$(cat)"
FILE="$(jq -r '.tool_input.file_path // ""' <<<"$IN")"
case "$FILE" in *.cs|*.shader|*.hlsl|*.asmdef) ;; *) exit 0 ;; esac
[[ -f "$FILE" ]] || exit 0
source "$(dirname "$0")/lib.sh"
OUT="$($LINT "$FILE" 2>&1)"; RC=$?
[[ -z "$OUT" ]] && exit 0
if [[ $RC -ne 0 ]]; then
  { echo "lint found problems in the file you just edited — fix the errors (rules: .claude/rules/*.md):"; echo "$OUT"; } >&2
  exit 2
fi
jq -n --arg c "lint warnings (fix or justify with '// lint-ignore <RULE> <reason>'):
$OUT" '{hookSpecificOutput:{hookEventName:"PostToolUse",additionalContext:$c}}'
