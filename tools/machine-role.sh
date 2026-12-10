#!/usr/bin/env bash
# Print this machine's role in the two-machine workflow (docs/agent/workflow.md#two-machines):
#   windows — Meta Horizon Link host: XR play over Link, XR captures, frame timing, Windows builds
#   mac     — authoring: code + EditMode tests, builders, Blender, non-XR captures (Link is Windows-only)
#   other   — unknown OS: treat as mac (no XR checks)
# With --link (Windows only), also report whether the Meta Horizon Link app is installed.
# With --adb (any OS), report whether adb is on PATH and how many devices are attached and authorized
# (a Quest for standalone testing, skill quest-standalone): "adb=yes devices=N" or "adb=no devices=0".
set -uo pipefail
if [[ "${1:-}" == "--adb" ]]; then
  if command -v adb >/dev/null 2>&1; then
    N="$(adb devices 2>/dev/null | awk 'NR>1 && $2=="device"{n++} END{print n+0}')"
    echo "adb=yes devices=$N"
  else
    echo "adb=no devices=0"
  fi
  exit 0
fi
case "$(uname -s)" in
  Darwin) ROLE=mac ;;
  MINGW*|MSYS*|CYGWIN*) ROLE=windows ;;
  *) ROLE=other ;;
esac
if [[ "${1:-}" == "--link" && "$ROLE" == windows ]]; then
  LINK=no
  for d in "/c/Program Files/Meta Horizon" "/c/Program Files/Oculus"; do [[ -d "$d" ]] && LINK=yes; done
  echo "$ROLE link-app=$LINK"
else
  echo "$ROLE"
fi
