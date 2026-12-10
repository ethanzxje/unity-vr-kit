#!/usr/bin/env bash
# Set up a game repo for the unity-vr-kit plugin. Works before the Unity project exists (a new game starts with
# documents: Phase 0 concept, Phase 1 design). Copies what a plugin cannot ship: path-scoped rules, the project
# profile, CLAUDE.md, the design-doc set (GDD + roadmap with phase gates), playtest/release templates, agent docs and
# permissions. Never overwrites an existing file: it prints "skip" and you merge by hand.
# Usage: <kit>/scripts/init-project.sh [path/to/game-repo] [--extra <skill>]...
#   --extra boat-physics   also copy an optional skill from <kit>/extras/skills/ into .claude/skills/
#   --no-docs              do not copy the design-doc templates (an existing game keeps its own docs; point the
#                          profile's doc keys at them instead)
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
DEST=""; EXTRAS=(); DOCS=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    --extra) EXTRAS+=("${2:?--extra needs a skill name}"); shift ;;
    --no-docs) DOCS=0 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) DEST="$1" ;;
  esac; shift
done
DEST="${DEST:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
[[ -d "$DEST" ]] || { echo "FAIL no such folder: $DEST"; exit 1; }
if [[ -d "$DEST/Assets" ]]; then echo "Unity project found: $DEST"
else echo "note: $DEST has no Assets/ yet — fine for a new game: skill project-setup creates the Unity project in Phase 1"; fi
put() { # put <template relative to templates/> <target relative to DEST>
  local src="$KIT/templates/$1" dst="$DEST/$2"
  [[ -e "$src" ]] || { echo "miss   $1 (not in this kit version)"; return; }
  if [[ -e "$dst" ]]; then echo "skip   $2 (exists — compare with $src)"; return; fi
  mkdir -p "$(dirname "$dst")"; cp "$src" "$dst"; echo "added  $2"
}
put project.env            .claude/project.env
put settings.json          .claude/settings.json
for r in "$KIT"/templates/rules/*.md; do put "rules/$(basename "$r")" ".claude/rules/$(basename "$r")"; done
put CLAUDE.md              CLAUDE.md
put docs/agent/workflow.md docs/agent/workflow.md
put docs/agent/handoff.md  docs/agent/handoff.md
put docs/agent/tooling.md  docs/agent/tooling.md
if [[ $DOCS == 1 ]]; then
  for f in "$KIT"/templates/docs/game/*.md; do put "docs/game/$(basename "$f")" "docs/game/$(basename "$f")"; done
  for d in playtests release; do
    [[ -d "$KIT/templates/docs/$d" ]] || continue
    for f in "$KIT/templates/docs/$d"/*.md; do
      [[ -e "$f" ]] || continue
      # The release checklist and test plan are created by skill release in Phase 5 (status.py reads the checklist
      # as "release started"); copy them as templates only.
      case "$d/$(basename "$f")" in
        release/*) put "docs/$d/$(basename "$f")" "docs/$d/templates/$(basename "$f")" ;;
        *)         put "docs/$d/$(basename "$f")" "docs/$d/$(basename "$f")" ;;
      esac
    done
  done
fi
for x in ${EXTRAS[@]+"${EXTRAS[@]}"}; do
  if [[ ! -d "$KIT/extras/skills/$x" ]]; then echo "FAIL no extra skill '$x' (have: $(ls "$KIT/extras/skills" | tr '\n' ' '))"; continue; fi
  if [[ -e "$DEST/.claude/skills/$x" ]]; then echo "skip   .claude/skills/$x (exists)"; continue; fi
  mkdir -p "$DEST/.claude/skills"; cp -R "$KIT/extras/skills/$x" "$DEST/.claude/skills/$x"; echo "added  .claude/skills/$x"
done
GI="$DEST/.gitignore"
add_ignore() { grep -qxF "$1" "$GI" 2>/dev/null || { printf '%s\n' "$1" >> "$GI"; echo "added  $1 to .gitignore"; }; }
grep -q 'unity-vr-kit' "$GI" 2>/dev/null || printf '\n# unity-vr-kit: local agent state, player builds, signing keys\n' >> "$GI"
add_ignore '.claude/state/'
add_ignore '/Builds/'
add_ignore '*.keystore'
add_ignore '*.jks'
cat <<MSG

Next:
1. Install the kit and its plugin dependencies for this repo (shell, in the game repo):
     claude plugin marketplace add meta-quest/agentic-tools          # meta-vr
     claude plugin marketplace add <kit GitHub repo or local path>    # unity-vr-kit
     claude plugin install unity-vr-kit@unity-vr-kit --scope project
   In .claude/settings.json replace OWNER/unity-vr-kit with the kit's GitHub repo.
2. Tools on PATH: jq, python3, git (Windows: Git for Windows bash); unity (Unity CLI) before Phase 1;
   adb when TARGET includes quest.
3. Restart Claude Code in the repo and say what game you want to make: skill game-pipeline starts Phase 0
   (game-concept fills .claude/project.env, CLAUDE.md and docs/game/ with you).
   Existing game: run with --no-docs, point the doc keys in .claude/project.env at your docs.
MSG
