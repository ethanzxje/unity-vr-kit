#!/usr/bin/env bash
# Shared by the hooks: KIT = this plugin, ROOT = the game project (cd there), then load the project profile
# (<project>/.claude/project.env) and default the kit tools.
KIT="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"; cd "$ROOT" || exit 0
# shellcheck disable=SC1091
[[ -f .claude/project.env ]] && source .claude/project.env
: "${LINT:=python3 -I $KIT/tools/lint/lint.py}" "${DOCS_CHECK:=python3 -I $KIT/tools/lint/docs_check.py}"
: "${GAME_NAME:=$(basename "$ROOT")}" "${ROADMAP:=docs/game/10-roadmap.md}" "${HANDOFF:=docs/agent/handoff.md}"
: "${WORKFLOW_DOC:=docs/agent/workflow.md}" "${DOCS_INDEX:=docs/game/README.md}" "${PLATFORM:=}" "${TARGET:=}"
STATUS="python3 -I $KIT/tools/pipeline/status.py"
roadmap_phase() { [[ -f "$ROADMAP" ]] && sed -n 's/^\*\*Current phase: \([^*]*\)\*\*.*/\1/p' "$ROADMAP" | head -1; }
