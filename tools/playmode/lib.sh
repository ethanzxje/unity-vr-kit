#!/usr/bin/env bash
# Shared helpers for scripted Play mode runs (skill unity-verify §2). A game's scenario script sources it:
#   . "${UNITY_VR_KIT:?path to the kit}/tools/playmode/lib.sh"   (or copy it next to the scenarios)
# Every runner stops Play mode on exit, prints PASS/FAIL per check and exits non-zero when a check fails.
set -uo pipefail
PROJECT="${UNITY_PROJECT_ROOT:-${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}}"
# The project profile (names used by the XR helpers below).
# shellcheck disable=SC1091
[[ -f "$PROJECT/.claude/project.env" ]] && source "$PROJECT/.claude/project.env"
: "${NAMESPACE:=MyVrGame}" "${CAPTURES_DIR:=docs/captures}" "${RIG_WRITERS:=}"
: "${EDITOR_NAMESPACE:=$NAMESPACE.EditorTools}"
CHECK_FAIL=0
ucmd() { unity command "$@" --project-path "$PROJECT" --no-banner 2>/dev/null; }
# Run C# in the Editor and print the returned value (a string). Usage: eval_cs 'return ...;'
eval_cs() {
  local out rc
  out="$(unity command script eval --format json --timeout "${EVAL_TIMEOUT:-30}" --code "$1" --project-path "$PROJECT" --no-banner 2>&1)"; rc=$?
  if [[ $rc != 0 ]]; then echo "EVAL_ERROR rc=$rc $(tr '\n' ' ' <<<"$out" | cut -c1-600)"; return 0; fi
  python3 -I -c '
import json,sys
raw=sys.stdin.read().strip()
try: r=json.loads(raw)
except Exception: print(raw); sys.exit(0)
print(r if isinstance(r,str) else json.dumps(r))' <<<"$out"
}
check() { # check <label> <python bool expression using v> <value>
  local label="$1" expr="$2" v="$3"
  if V="$v" python3 -I -c "import os; v=os.environ['V']; import sys; sys.exit(0 if ($expr) else 1)"; then
    echo "  PASS $label ($v)"; else echo "  FAIL $label ($v)"; CHECK_FAIL=1; fi
}
play_start() {
  ucmd editor set_auto_tick --enabled true --persist false >/dev/null
  ucmd editor.playmode start >/dev/null
  unity status --until-ready --project-path "$PROJECT" --no-banner >/dev/null 2>&1
}
play_stop() { ucmd editor.playmode stop >/dev/null 2>&1 || true; }
# Wait until a C# bool expression is true or the timeout (s) passes. Statements may come first, separated by ';'
# (e.g. "$L !lamp.Revealing"): the text after the last ';' is the condition. Usage: wait_for '<bool expr>' 30
wait_for() {
  local expr="$1" timeout="${2:-30}" t=0 pre="" cond="$1"
  if [[ "$expr" == *";"* ]]; then pre="${expr%;*};"; cond="${expr##*;}"; fi
  while (( t < timeout )); do
    [[ "$(eval_cs "$pre return ($cond) ? \"yes\" : \"no\";")" == "yes" ]] && return 0
    sleep 1; t=$((t+1))
  done
  echo "  … wait_for timed out after ${timeout}s: ${cond:0:120}" >&2
  return 1
}
console_errors() { ucmd console get --level error --tail 50 --result-only | python3 -I -c '
import json,sys
# The unity CLI bridge logs its own dropped HTTP connections as errors: tool noise, not game errors.
NOISE=("Failed to handle /api/","Pipeline: unhandled error serving")
e=[x for x in json.load(sys.stdin).get("entries",[]) if not (x.get("message","") or "").startswith(NOISE)]
print(len(e))
for x in e[:10]: print("   ", (x.get("message","") or "").splitlines()[0][:220], file=sys.stderr)'; }
finish() { if [[ $CHECK_FAIL == 0 ]]; then echo "SCENARIO OK"; else echo "SCENARIO FAILED"; fi; exit $CHECK_FAIL; }


# --- XR: Play mode through the Meta XR Simulator and captures of what XR shows (the core framework's
# <EDITOR_NAMESPACE>.Capture.XrCaptureTool, scaffolded by tools/unity/scaffold_core.py). Simulator install and
# configuration: meta-vr skill hz-xr-simulator-install-and-configure; driving it from the shell: hz-xr-simulator-control.
XRT="$EDITOR_NAMESPACE.Capture.XrCaptureTool"
# Activate the Simulator (no dialogs), enter Play, wait for the XR runtime. Fails unless it is the Simulator.
# XR_SELFTEST_NO_XR=1 stops the XR loader right after entering Play: proves the runtime check fails without XR
# (deactivating the Simulator does not help: the Editor process keeps its runtime until the Editor restarts).
xr_play_start() {
  local u=0; until unity status --project-path "$PROJECT" --no-banner 2>/dev/null | grep -q ready || (( u > 300 )); do sleep 2; u=$((u+2)); done
  local a; a="$(EVAL_TIMEOUT=300 eval_cs "return $XRT.ActivateSimulator();")" # may wait for a domain reload
  [[ "$a" == activated ]] || { echo "FAIL Simulator activation: $a"; return 1; }
  play_start
  wait_for 'UnityEditor.EditorApplication.isPlaying && UnityEngine.Time.frameCount > 60' 90 || { echo "FAIL Play mode did not start"; return 1; }
  if [[ "${XR_SELFTEST_NO_XR:-0}" == 1 ]]; then
    eval_cs 'var m=UnityEngine.XR.Management.XRGeneralSettings.Instance.Manager; m.StopSubsystems(); m.DeinitializeLoader(); return "xr stopped";'
  fi
  local rt="" t=0
  while (( t < 30 )); do rt="$(eval_cs "return $XRT.RuntimeName();")"; [[ "$rt" == *Simulator* ]] && break; sleep 1; t=$((t+1)); done
  if [[ "$rt" != *Simulator* ]]; then echo "FAIL OpenXR runtime is '$rt', not the Meta XR Simulator"; return 1; fi
  echo "  PASS XR runtime: $rt"
}
# xr_shot <out base path (absolute) without extension>: <base>.xr.png = Game view (the XR eye texture),
# <base>.camera.png = the same left-eye framing rendered by a non-XR mono camera (same size), so a difference
# between the two is the render path (a shader broken in stereo), not the framing.
xr_shot() {
  local base="$1" size; mkdir -p "$(dirname "$base")"
  ucmd capture game_view --source screen --output-path "$base.xr.png" >/dev/null
  [[ -s "$base.xr.png" ]] || return 1
  size=$(python3 -I -c 'import struct,sys; d=open(sys.argv[1],"rb").read(24); print("%d, %d" % struct.unpack(">II", d[16:24]))' "$base.xr.png")
  [[ "$(eval_cs "return $XRT.RenderEyeReference(\"$base.camera.png\", $size);")" == ok* ]] && [[ -s "$base.camera.png" ]]
}
