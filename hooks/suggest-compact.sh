#!/usr/bin/env bash
# PostToolUse (Edit|Write|MultiEdit|Bash): strategic-compact reminder (idea from ECC's strategic-compact,
# github.com/affaan-m/ECC, MIT). Primary signal: context size = input + cache_read + cache_creation tokens of the last
# assistant turn in the transcript; reminds at COMPACT_AT_TOKENS (default 160k) and every COMPACT_EVERY_TOKENS (60k)
# after. Fallback when the transcript has no usage: tool-call count (COMPACT_FIRST 60, COMPACT_EVERY 30).
set -uo pipefail
IN="$(cat)"
SID="$(jq -r '.session_id // "default"' <<<"$IN" | tr -cd 'A-Za-z0-9_-')"; SID="${SID:-default}"
TP="$(jq -r '.transcript_path // ""' <<<"$IN")"
ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"; DIR="$ROOT/.claude/state"; mkdir -p "$DIR"
msg() {
  jq -n --arg c "Context check ($1). At the next milestone — research done, a roadmap item verified and documented, or before switching from planning to implementation — run skill \`handoff\`, then suggest /compact to the user. Never compact mid-implementation (half-edited files, verify failing)." \
    '{hookSpecificOutput:{hookEventName:"PostToolUse",additionalContext:$c}}'
  exit 0
}
TOK=""
if [[ -n "$TP" && -f "$TP" ]]; then
  TOK="$(tail -n 300 "$TP" | jq -r 'select(.message.usage) | .message.usage | ((.input_tokens//0)+(.cache_read_input_tokens//0)+(.cache_creation_input_tokens//0))' 2>/dev/null | tail -1)"
fi
if [[ "$TOK" =~ ^[0-9]+$ && "$TOK" -gt 0 ]]; then
  AT="${COMPACT_AT_TOKENS:-160000}"; EVERY="${COMPACT_EVERY_TOKENS:-60000}"
  (( TOK >= AT )) || exit 0
  STEP=$(( (TOK - AT) / EVERY )); F="$DIR/compact-step-$SID"
  [[ "$(cat "$F" 2>/dev/null)" == "$STEP" ]] && exit 0
  echo "$STEP" > "$F"; msg "~$(( TOK / 1000 ))k tokens in context"
fi
F="$DIR/toolcount-$SID"; N=$(( $(cat "$F" 2>/dev/null || echo 0) + 1 )); echo "$N" > "$F"
[[ -n "$TOK" ]] && exit 0   # usage known and below the threshold
FIRST="${COMPACT_FIRST:-60}"; EV="${COMPACT_EVERY:-30}"
(( N >= FIRST && (N - FIRST) % EV == 0 )) && msg "$N tool calls this session"
exit 0
