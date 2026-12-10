#!/usr/bin/env bash
# Watch the Unity Editor of this project during unattended runs and say so when it stops answering the `unity` CLI
# (typically a modal dialog such as "scene(s) changed on disk", autopilot Waiting #9), instead of the run waiting hours.
# Usage: <kit>/tools/unity/editor-watchdog.sh [--every <s>=60] [--grace <s>=300] [--once]
#   Probes the Editor with a trivial script eval every --every seconds (each probe gets 30 s). When probes have failed
#   for --grace seconds it prints one line "EDITOR BLOCKED since <time> …", posts a macOS notification, and keeps
#   watching; it prints "EDITOR OK again" when the Editor answers again. --once probes once (exit 0 ok, 1 blocked).
# Agents run it in the background (Monitor / run_in_background) and on "EDITOR BLOCKED" notify the user
# (PushNotification) and continue with work that does not need the Editor.
set -uo pipefail
cd "${UNITY_PROJECT_ROOT:-${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}}"
EVERY=60 GRACE=300 ONCE=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --every) EVERY="$2"; shift ;;
    --grace) GRACE="$2"; shift ;;
    --once) ONCE=1 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
  shift
done

probe() { # 0 = the Editor answered within 30 s
  unity command script eval --code 'return 1;' --project-path . --result-only --no-banner >/dev/null 2>&1 &
  local pid=$! t=0
  while kill -0 "$pid" 2>/dev/null; do
    if (( t >= 30 )); then kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null; return 1; fi
    sleep 1; t=$((t + 1))
  done
  wait "$pid"
}

if (( ONCE )); then probe && { echo "EDITOR OK"; exit 0; }; echo "EDITOR BLOCKED (no answer in 30 s)"; exit 1; fi

first_fail=0 reported=0
while true; do
  if probe; then
    (( reported )) && echo "EDITOR OK again $(date +%H:%M:%S)"
    first_fail=0 reported=0
  else
    now=$(date +%s)
    (( first_fail == 0 )) && first_fail=$now
    if (( !reported && now - first_fail >= GRACE )); then
      since=$(date -r "$first_fail" +%H:%M:%S)
      echo "EDITOR BLOCKED since $since: the Editor does not answer the unity CLI (look for a modal dialog in Unity)"
      osascript -e 'display notification "Unity does not answer the CLI - check for a dialog" with title "Unity agent autopilot"' \
        >/dev/null 2>&1 || true
      reported=1
    fi
  fi
  sleep "$EVERY"
done
