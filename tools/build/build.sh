#!/usr/bin/env bash
# Player build through the open Unity Editor (skills release, pcvr-link, quest-standalone).
#   build.sh <windows|android> [--dev] [--install]
#     --dev      development build (Profiler, logs); default is a release build
#     --install  android only: adb install -r the newest .apk under <BUILDS_DIR>/android and launch <APP_ID>
# Calls the project's BUILD_ENTRY (profile; default <EDITOR_NAMESPACE>.Build.BuildScript.Build) via
# `unity command script eval`. Contract of BUILD_ENTRY(string target, bool development): returns a one-line summary
# that contains the BuildResult name ("Succeeded" on success) plus size/time/output path, and throws on bad input.
# Notes (Unity 6000.3 script reference): BuildProfile.SetActiveBuildProfile is deferred to the next Editor update and
# a platform switch reimports the project (minutes, Editor busy) — switch once per session, not per build. In batch
# mode a profile for a non-active platform is unsupported (use the -activeBuildProfile argument); this script never
# starts a batchmode Unity next to the open Editor.
# Output: `== section`, PASS/FAIL lines, last line BUILD OK | BUILD FAILED. Exit 0 ok, 1 failed, 2 no Editor / usage.
set -uo pipefail
KIT="$(cd "$(dirname "$0")/../.." && pwd)"
PROJECT="${UNITY_PROJECT_ROOT:-${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}}"; cd "$PROJECT" || exit 2
# shellcheck disable=SC1091
[[ -f .claude/project.env ]] && source .claude/project.env
: "${EDITOR_NAMESPACE:=Game.EditorTools}" "${BUILDS_DIR:=Builds}" "${APP_ID:=}"
: "${BUILD_ENTRY:=$EDITOR_NAMESPACE.Build.BuildScript.Build}" "${BUILD_TIMEOUT:=3600}"

TARGET=""; DEV=false; INSTALL=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    windows|android) TARGET="$1" ;;
    --dev) DEV=true ;;
    --install) INSTALL=1 ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1 (usage: build.sh <windows|android> [--dev] [--install])" >&2; exit 2 ;;
  esac; shift
done
[[ -z "$TARGET" ]] && { echo "usage: build.sh <windows|android> [--dev] [--install]" >&2; exit 2; }
[[ $INSTALL == 1 && "$TARGET" != android ]] && { echo "--install is for android builds only" >&2; exit 2; }
[[ "$BUILD_ENTRY" =~ ^[A-Za-z_][A-Za-z0-9_.]*$ ]] || { echo "FAIL BUILD_ENTRY is not a method name: $BUILD_ENTRY"; exit 2; }
FAIL=0

echo "== Editor"
if ! unity status --project-path "$PROJECT" --no-banner 2>/dev/null | grep -q ready; then
  echo "FAIL No open/ready Unity Editor for $PROJECT — open the project (unity projects open .) and rerun."
  echo "BUILD FAILED"; exit 2
fi
echo "  PASS ready"

if [[ -n "$(git status --porcelain 2>/dev/null)" && "$DEV" == false ]]; then
  echo "  note: uncommitted changes — a release candidate must come from a committed tree (skill release)"
fi

echo "== Build $TARGET ($([[ $DEV == true ]] && echo development || echo release)) via $BUILD_ENTRY"
START="$(date +%s)"
OUT="$(unity command script eval --timeout "$BUILD_TIMEOUT" --code "return $BUILD_ENTRY(\"$TARGET\", $DEV);" \
  --project-path "$PROJECT" --result-only --no-banner 2>&1)"; RC=$?
SUMMARY="$(tr '\n' ' ' <<<"$OUT" | cut -c1-600)"
if [[ $RC -ne 0 ]]; then
  echo "FAIL script eval rc=$RC: $SUMMARY"; FAIL=1
elif grep -q "Succeeded" <<<"$OUT"; then
  echo "  PASS $SUMMARY"
else
  echo "FAIL build did not succeed: $SUMMARY"; FAIL=1
fi
echo "  time $(( $(date +%s) - START )) s"

newest() { # newest file matching $2 under $1
  find "$1" -maxdepth 3 -type f -name "$2" 2>/dev/null | while IFS= read -r f; do
    printf '%s\t%s\n' "$(stat -f %m "$f" 2>/dev/null || stat -c %Y "$f")" "$f"; done | sort -rn | head -1 | cut -f2-
}

if [[ $FAIL == 0 ]]; then
  echo "== Output"
  case "$TARGET" in
    android) ART="$(newest "$BUILDS_DIR/android" '*.apk')" ;;
    windows) ART="$(newest "$BUILDS_DIR/windows" '*.exe')" ;;
  esac
  if [[ -z "${ART:-}" ]]; then echo "FAIL no build output under $BUILDS_DIR/$TARGET"; FAIL=1
  else
    MT="$(stat -f %m "$ART" 2>/dev/null || stat -c %Y "$ART")"
    if (( MT < START )); then echo "FAIL newest output $ART is older than this build"; FAIL=1
    else
      echo "  PASS $ART ($(du -sh "$(dirname "$ART")" | cut -f1) folder)"
      if [[ "$TARGET" == android ]]; then
        SZ="$(wc -c <"$ART" | tr -d ' ')"
        if (( SZ >= 1073741824 )); then echo "FAIL APK is $((SZ / 1048576)) MB — must be under 1 GB (VRC.Quest.Packaging.5)"; FAIL=1
        else echo "  PASS APK $((SZ / 1048576)) MB (< 1 GB)"; fi
      fi
    fi
  fi
fi

if [[ $FAIL == 0 && $INSTALL == 1 ]]; then
  echo "== Install"
  ROLE="$("$KIT/tools/machine-role.sh" --adb 2>/dev/null)"
  if ! grep -q "adb=yes" <<<"$ROLE" || grep -q "devices=0" <<<"$ROLE"; then
    echo "FAIL no headset over adb ($ROLE) — connect the Quest, accept USB debugging, rerun; or mark the item PENDING Quest"; FAIL=1
  elif ! adb install -r "$ART" >/dev/null 2>&1; then
    echo "FAIL adb install -r $ART"; FAIL=1
  else
    echo "  PASS installed $(basename "$ART")"
    if [[ -n "$APP_ID" ]]; then
      if adb shell monkey -p "$APP_ID" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; then echo "  PASS launched $APP_ID"
      else echo "FAIL could not launch $APP_ID (check APP_ID in .claude/project.env)"; FAIL=1; fi
    else
      echo "  note: APP_ID not set in .claude/project.env — not launched"
    fi
  fi
fi

[[ $FAIL == 0 ]] && echo "BUILD OK" || echo "BUILD FAILED"
exit $FAIL
