#!/usr/bin/env bash
# Print a hash of the uncommitted source changes that need a Unity verify (C#, shaders, asmdefs, input actions,
# UI Toolkit files, package manifest), or "clean". Scenes/prefabs/.asset/.meta are left out: Unity rewrites them itself.
# Used by verify.sh (writes .claude/state/verify.stamp on success) and the Stop hook (stop-verify-gate.sh).
set -uo pipefail
cd "${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
LIST="$(git status --porcelain=v1 -uall -- Assets Packages/manifest.json 2>/dev/null \
  | grep -E '\.(cs|shader|hlsl|cginc|asmdef|asmref|inputactions|uxml|uss|shadergraph|shadersubgraph)$|manifest\.json$' | sort)"
[[ -z "$LIST" ]] && { echo clean; exit 0; }
{
  echo "$LIST"
  while IFS= read -r line; do
    f="${line:3}"; f="${f#\"}"; f="${f%\"}"; f="${f##* -> }"
    [[ -f "$f" ]] && shasum "$f"
  done <<<"$LIST"
} | shasum | cut -c1-40
