#!/usr/bin/env bash
# Capture what the headset shows: Play mode through the Meta XR Simulator (OpenXR runtime checked), the head posed on
# each CaptureView_* of the scene, and per view both <view>.xr.png (the XR eye texture shown in the Game view) and
# <view>.camera.png (the same left-eye framing through a non-XR camera), plus stats.txt (render setup, draw calls,
# batches, tris per view). This is the default <XR_CAPTURE> of the kit (profile key empty = this script).
# Usage: capture-xr.sh [--out <folder>] <scene path> [view …]   (no views = every CaptureView_* in the loaded scenes)
#   <scene path>: a content scene (opened next to the persistent scene, as GameFlow has it) or the persistent scene
#   writes <CAPTURES_DIR>/<folder>/xr/ (default folder: <scene name>/<YYYY-MM-DD>)
# Needs: the open Editor, the core framework's XrCaptureTool (tools/unity/scaffold_core.py), the Meta XR Simulator
# installed and configured (meta-vr skill hz-xr-simulator-install-and-configure). Exit 1 when the runtime is not the
# Simulator, a view is missing or a capture is empty; exit 2 on usage errors or unsaved scenes.
# shellcheck disable=SC1091
. "$(dirname "$0")/lib.sh"
FOLDER=""
while [[ "${1:-}" == --* ]]; do
  case "$1" in
    --out) FOLDER="${2:?--out needs a folder}"; shift 2 ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
done
SCENE="${1:?usage: $0 [--out <folder>] <scene path> [view …]}"; shift
[[ "$SCENE" =~ ^Assets/[A-Za-z0-9_/.\ -]+\.unity$ && "$SCENE" != *..* ]] || { echo "bad scene path: $SCENE"; exit 2; }
NAME="$(basename "$SCENE" .unity)"
FOLDER="${FOLDER:-$NAME/$(date +%Y-%m-%d)}"
[[ "$FOLDER" =~ ^[A-Za-z0-9._/-]+$ && "$FOLDER" != *..* ]] || { echo "bad folder: $FOLDER"; exit 2; }
OUT="$PROJECT/$CAPTURES_DIR/$FOLDER/xr"

[[ "$(eval_cs "return $XRT.Views() != null ? \"present\" : \"\";")" == present ]] \
  || { echo "FAIL $XRT not found: scaffold the core framework (tools/unity/scaffold_core.py) and run verify.sh"; exit 1; }
if [[ "$(eval_cs 'return UnityEditor.EditorApplication.isPlaying ? "yes" : "no";')" == yes ]]; then
  echo "SKIP: the Editor is in Play mode (if the user started it, ask them to stop it)"; exit 2
fi
O="$(eval_cs "return $XRT.OpenForPlay(\"$SCENE\");")"
if [[ "$O" == *unsaved* ]]; then echo "SKIP: $O"; exit 2; fi
[[ "$O" == ok ]] || { echo "FAIL $O"; exit 1; }
trap 'eval_cs "return $XRT.End();" >/dev/null; play_stop' EXIT
echo "== capture-xr $NAME → $CAPTURES_DIR/$FOLDER/xr"
xr_play_start || exit 1
sleep 3

VIEWS=("$@")
if [[ ${#VIEWS[@]} == 0 ]]; then IFS=, read -r -a VIEWS <<<"$(eval_cs "return $XRT.Views();")"; fi
[[ ${#VIEWS[@]} -gt 0 && -n "${VIEWS[0]}" ]] || { echo "FAIL no CaptureView_* in $NAME (level builders place them: skill level-design)"; exit 1; }
B="$(eval_cs "return $XRT.Begin(\"$RIG_WRITERS\");")"; [[ "$B" == ok* ]] || { echo "FAIL $B"; exit 1; }
mkdir -p "$OUT"
{ echo "# capture-xr $(date '+%Y-%m-%d %H:%M') — runtime '$(eval_cs "return $XRT.RuntimeName();")', scene $NAME, XR Game view + mono camera"
  echo "# render: $(eval_cs "return $XRT.RenderInfo();")"
  echo "# drawCalls/batches/tris: render profiler of the XR frame (includes Editor overhead); renderers/frustumTris: eye frustum"
  echo -e "view\tdrawCalls\tbatches\ttris\trenderers\tfrustumTris"; } > "$OUT/stats.txt"
for v in "${VIEWS[@]}"; do
  [[ "$v" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "  FAIL bad view name $v"; CHECK_FAIL=1; continue; }
  P="$(eval_cs "return $XRT.Pose(\"$v\");")"
  if [[ "$P" != ok ]]; then echo "  FAIL $v: $P"; CHECK_FAIL=1; continue; fi
  sleep 1.5
  eval_cs "return $XRT.Stats(\"$v\");" >> "$OUT/stats.txt"
  if xr_shot "$OUT/$v"; then echo "  PASS $v"; else echo "  FAIL $v: empty capture"; CHECK_FAIL=1; fi
done
cat "$OUT/stats.txt"
check "console errors" 'v=="0"' "$(console_errors)"
echo "Open the .xr.png files (Read) before judging: a state read is not proof something draws in both eyes."
finish
