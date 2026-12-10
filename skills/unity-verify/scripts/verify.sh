#!/usr/bin/env bash
# Quick check of the project in the open Unity Editor:
#   Editor ready → recompile → lint (conventions + .meta + XR shaders) → docs integrity → console errors → EditMode tests
#   [→ PlayMode tests + fast scenario set (Simulator, human-style input, XR visibility)].
# Usage (from the game repo): "${CLAUDE_PLUGIN_ROOT}/skills/unity-verify/scripts/verify.sh" [--playmode] [--filter <test name>] [--no-recompile]
# On success writes the change fingerprint to .claude/state/verify.stamp (read by the Stop hook).
# Exit 0 = clean; 1 = compile error / console error / failing test; 2 = cannot reach the Editor.
set -uo pipefail
KIT="$(cd "$(dirname "$0")/../../.." && pwd)"
PROJECT="${UNITY_PROJECT_ROOT:-${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}}"; cd "$PROJECT" || exit 2
# Project profile: LINT, DOCS_CHECK, SCENARIOS (defaults: the kit's own tools; no scenario list = no scenarios).
[[ -f .claude/project.env ]] && source .claude/project.env
: "${LINT:=python3 -I $KIT/tools/lint/lint.py}" "${DOCS_CHECK:=python3 -I $KIT/tools/lint/docs_check.py}" "${SCENARIOS:=}"
PLAYMODE=0; FILTER=""; RECOMPILE=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    --playmode) PLAYMODE=1 ;;
    --filter) FILTER="$2"; shift ;;
    --no-recompile) RECOMPILE=0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac; shift
done
u() { unity command "$@" --project-path "$PROJECT" --result-only --no-banner 2>/dev/null; }
py() { python3 -I -c "$1"; }
FAIL=0

echo "== Editor"
if ! unity status --project-path "$PROJECT" --no-banner 2>/dev/null | grep -q ready; then
  echo "FAIL No open/ready Unity Editor for $PROJECT — open the project (unity projects open .) and rerun."; exit 2
fi
echo "  PASS ready"

if [[ $RECOMPILE == 1 ]]; then
  echo "== Recompile"
  u script recompile >/dev/null
  for _ in $(seq 1 90); do
    ST="$(u script recompile_status)"
    S="$(echo "$ST" | py 'import json,sys; print(json.load(sys.stdin).get("status",""))')"
    [[ "$S" == "completed" || "$S" == "up_to_date" || "$S" == "idle" ]] && break
    sleep 2
  done
  if echo "$ST" | py 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get("compilationFailed") or d.get("failed") else 1)'; then
    echo "FAIL Compile errors:"; echo "$ST" | py 'import json,sys; [print("   ", e if isinstance(e,str) else e.get("message",e)) for e in json.load(sys.stdin).get("errors",[])]'
    FAIL=1
  else
    echo "  PASS compile clean ($S)"
  fi
fi

echo "== Lint ($LINT --all --meta)"
LINTOUT="$($LINT --all --meta 2>&1)"; LRC=$?
if [[ $LRC -eq 0 ]]; then echo "  PASS $(tail -1 <<<"$LINTOUT")"; grep -E ': warning ' <<<"$LINTOUT" | sed 's/^/    /' | head -20
else echo "FAIL lint errors:"; grep -vE ': warning |^lint:' <<<"$LINTOUT" | sed 's/^/   /' | head -40; FAIL=1; fi

echo "== Docs integrity ($DOCS_CHECK)"
DOC="$($DOCS_CHECK 2>&1)"
if [[ $? -eq 0 ]]; then echo "  PASS $(tail -1 <<<"$DOC")"; else echo "FAIL docs check:"; sed 's/^/   /' <<<"$DOC" | head -30; FAIL=1; fi

echo "== Console (error)"
CON="$(u console get --level error --tail 30)"
N="$(echo "$CON" | py 'import json,sys; print(len(json.load(sys.stdin).get("entries",[])))' 2>/dev/null || echo "?")"
if [[ "$N" == "0" ]]; then echo "  PASS 0 errors"; else
  echo "FAIL $N errors in console (may include old ones — clear with: unity command console clear):"
  echo "$CON" | py 'import json,sys; [print("   ", (e.get("message","") or "").splitlines()[0][:200]) for e in json.load(sys.stdin).get("entries",[])]'
  FAIL=1
fi

run_tests() { # $1 = editor|playmode
  local mode="$1" out
  local args=(test run --mode "$mode")
  [[ -n "$FILTER" ]] && args+=(--filter "$FILTER")
  if [[ "$mode" == "playmode" ]]; then
    u "${args[@]}" --async-tests true >/dev/null
    for _ in $(seq 1 300); do
      out="$(u test status)"
      echo "$out" | py 'import json,sys; d=json.load(sys.stdin); s=json.dumps(d).lower(); sys.exit(0 if ("running" in s or "in_progress" in s) else 1)' || break
      sleep 2
    done
  else
    # Errors (e.g. "No EditMode tests found") go to stderr as text, results to stdout as JSON => merge both.
    out="$(unity command "${args[@]}" --project-path "$PROJECT" --no-banner --json 2>&1)"
  fi
  echo "$out" | python3 -I "$(dirname "$0")/summarize_tests.py" "$mode"
}

echo "== EditMode test"
run_tests editor || FAIL=1
if [[ $PLAYMODE == 1 ]]; then
  echo "== PlayMode test"; run_tests playmode || FAIL=1
  # The fast scenario set ($SCENARIOS) is part of every --playmode run; scripts live next to the list.
  echo "== Scenarios ($SCENARIOS)"
  NSC=0
  if [[ -z "$SCENARIOS" || ! -f "$PROJECT/$SCENARIOS" ]]; then
    echo "FAIL no scenario list: set SCENARIOS in .claude/project.env (a --playmode run needs runtime checks)"; FAIL=1
  else
  while read -r line <&3; do
    [[ -z "$line" || "$line" == \#* ]] && continue
    read -r -a sc <<<"$line"; NSC=$((NSC+1))
    SOUT="$("$PROJECT/$(dirname "$SCENARIOS")/${sc[0]}" "${sc[@]:1}" 2>&1 </dev/null)"
    if tail -1 <<<"$SOUT" | grep -q "SCENARIO OK"; then echo "  PASS ${sc[0]} ($(grep -c '  PASS ' <<<"$SOUT") checks)"
    else echo "FAIL ${sc[0]}:"; grep -E 'FAIL|EVAL_ERROR|timed out' <<<"$SOUT" | head -15 | sed 's/^/   /'; FAIL=1; fi
  done 3< "$PROJECT/$SCENARIOS" # fd 3: the scenarios' own commands must not eat the list
  if [[ $NSC == 0 ]]; then echo "FAIL no scenarios listed: a --playmode run needs runtime checks"; FAIL=1; fi
  fi
fi


if [[ $FAIL == 0 ]]; then
  mkdir -p "$PROJECT/.claude/state"
  mkdir -p "$PROJECT/.claude/state"; CLAUDE_PROJECT_DIR="$PROJECT" "$KIT/hooks/fingerprint.sh" > "$PROJECT/.claude/state/verify.stamp"
fi
[[ $FAIL == 0 ]] && echo "VERIFY OK" || echo "VERIFY FAILED"
exit $FAIL
