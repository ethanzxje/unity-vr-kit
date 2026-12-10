#!/usr/bin/env bash
# SessionStart: short context for the agent (stdout becomes context; keep it small). Values from .claude/project.env.
# Prints: machine role, pipeline position (tools/pipeline/status.py --brief), Editor status, git state, last handoff.
set -uo pipefail
source "$(dirname "$0")/lib.sh"
ROLE="$("$KIT/tools/machine-role.sh" --link 2>/dev/null || echo other)"
EDITOR="$(unity status --project-path . --no-banner 2>/dev/null | awk 'NR>1{print $2; exit}')"
echo "$GAME_NAME session context (target ${TARGET:-not decided yet (Phase 0)}${PLATFORM:+: $PLATFORM}; profile .claude/project.env; docs $DOCS_INDEX):"
if [[ ! -f .claude/project.env ]]; then
  echo "- No .claude/project.env: new game → run $KIT/scripts/init-project.sh here, then skill game-pipeline (Phase 0: game-concept)"
fi
echo "- Machine: $ROLE (roles: $WORKFLOW_DOC#machines)"
echo "- Kit: $KIT (pipeline: $STATUS · verify: $KIT/skills/unity-verify/scripts/verify.sh · lint: $LINT)"
MISSING=""; for c in unity jq python3 git; do command -v "$c" >/dev/null 2>&1 || MISSING+=" $c"; done
[[ "$TARGET" == quest || "$TARGET" == both ]] && { command -v adb >/dev/null 2>&1 || MISSING+=" adb"; }
[[ -n "$MISSING" ]] && echo "- Missing tools on PATH:$MISSING (see the kit README, Requirements)"
$STATUS --brief 2>/dev/null || echo "- Pipeline: status unavailable ($STATUS)"
if [[ -d Assets ]]; then echo "- Unity Editor: ${EDITOR:-not running} (verify needs it 'ready')"
else echo "- No Unity project yet (Assets/ missing): skill project-setup creates it in Phase 1"; fi
CH="$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"; echo "- Git: $CH uncommitted path(s) on $(git branch --show-current 2>/dev/null)"
if [[ -n "$HANDOFF" && -f "$HANDOFF" ]]; then
  echo "- Last handoff ($HANDOFF, $(git log -1 --format=%cs -- "$HANDOFF" 2>/dev/null || echo uncommitted)):"
  sed -n '/^## /,$p' "$HANDOFF" | head -30 | sed 's/^/    /'
fi
echo "Pipeline: skill game-pipeline (phases + gates). Loop per item: plan → test → implement → review → verify → remember (handoff) → improve. Commit only when asked."
