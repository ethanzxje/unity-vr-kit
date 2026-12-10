#!/usr/bin/env bash
# PreCompact (manual + auto): stdout becomes instructions for the compaction summary (Claude Code hooks docs), so the
# state an agent needs survives even an auto-compact that came before skill `handoff` ran. Also saves the snapshot to
# .claude/state/precompact.md. No LLM call. Idea from ECC's pre-compact hook (github.com/affaan-m/ECC, MIT).
set -uo pipefail
IN="$(cat)"
source "$(dirname "$0")/lib.sh"
TRIGGER="$(jq -r '.trigger // "?"' <<<"$IN")"
PHASE="$(roadmap_phase)"
FP="$("$KIT/hooks/fingerprint.sh" 2>/dev/null || echo ?)"
STAMP="$(cat .claude/state/verify.stamp 2>/dev/null || true)"
if [[ "$FP" == clean ]]; then VER="no unverified code changes"
elif [[ "$FP" == "$STAMP" ]]; then VER="last verify.sh passed on the current code"
else VER="code changed since the last passing verify.sh — must re-run before claiming done"; fi
SNAP="$(cat <<EOF
# Pre-compact snapshot ($(date '+%Y-%m-%d %H:%M'), trigger: $TRIGGER)
- Machine: $("$KIT/tools/machine-role.sh" 2>/dev/null) · branch $(git branch --show-current) · roadmap phase ${PHASE:-?}
- Verify state: $VER
- Uncommitted paths:
$(git status --short | head -40 | sed 's/^/    /')
EOF
)"
mkdir -p .claude/state; printf '%s\n' "$SNAP" > .claude/state/precompact.md
cat <<EOF
Compaction summary must keep: the pipeline phase, the current roadmap item and its acceptance numbers; files changed and why; the last
verify.sh result; open decisions and the user's answers (verbatim where short); what is blocked and on which machine or person
(mac / windows / quest / user); the next concrete step. Drop logs, file dumps and tool output already summarized.
$SNAP
EOF
if [[ -n "$HANDOFF" && -f "$HANDOFF" ]]; then echo "Last written handoff (may be older than this session's work):"; sed -n '/^## /,$p' "$HANDOFF" | head -40; fi
