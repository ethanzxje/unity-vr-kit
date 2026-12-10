"""PreToolUse (Bash): keep shell commands from rewriting Unity scene files behind the Editor's back.

Why: copying, moving or rewriting a .unity file the Editor has open makes it show the modal "scene(s) changed on disk"
dialog, which blocks the `unity` CLI until a human clicks it (visual pass V4 lost hours to it, autopilot Waiting #9).
  deny = a shell write to a scene under Assets/ (cp/rsync/ditto/install into it, mv/rm/ln of it, sed -i/perl -i,
         tee or > redirect onto it) — always; scenes change only through builders / the `unity` CLI.
  ask  = git commands that rewrite tracked files (checkout <path>, restore, reset --hard, stash push/pop/apply, switch,
         pull, merge, rebase, cherry-pick, revert, clean) while a Unity Editor is running — close the Editor or reload
         scenes from it first.
  deny = git hook bypass (--no-verify, core.hooksPath) — the LFS hooks must run (idea from ECC's block-no-verify).
Reads the hook JSON on stdin; prints a decision JSON or nothing.
"""
import json
import re
import shlex
import shutil
import subprocess
import sys

COPY_CMDS = {"cp", "rsync", "ditto", "install"}
MOVE_CMDS = {"mv", "rm", "ln", "unlink", "truncate"}
GIT_REWRITE = {"restore", "switch", "pull", "merge", "rebase", "cherry-pick", "revert", "clean"}


def decide(kind, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": kind,
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def is_scene(arg):
    return arg.endswith(".unity") and ("Assets/" in arg or not arg.startswith("/"))


def editor_running():
    try:
        if sys.platform == "win32" or shutil.which("tasklist"):
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Unity.exe", "/NH"], capture_output=True, text=True,
                                 timeout=5)
            return "Unity.exe" in out.stdout
        out = subprocess.run(["pgrep", "-if", "Unity.app/Contents/MacOS/Unity"], capture_output=True, timeout=3)
        return out.returncode == 0
    except Exception:
        return False


def segments(cmd):
    for part in re.split(r"&&|\|\||;|\||\n", cmd):
        try:
            words = shlex.split(part, posix=True)
        except ValueError:
            words = part.split()
        while words and (re.match(r"^\w+=", words[0]) or words[0] in ("sudo", "command", "env", "xargs", "time")):
            words = words[1:]
        if words:
            yield part, words


def main():
    data = json.load(sys.stdin)
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if ".unity" not in cmd and "git" not in cmd:
        return
    scene_msg = ("Shell writes to Unity scene files are denied: with the scene open the Editor shows a modal "
                 "'scene changed on disk' dialog that blocks the unity CLI until a human clicks it. Change scenes "
                 "through a builder (BUILDERS_DIR in .claude/project.env) or 'unity command ...' (skill unity-authoring).")
    for part, w in segments(cmd):
        name = w[0].rsplit("/", 1)[-1]
        args = [a for a in w[1:] if not a.startswith("-")]
        if name in COPY_CMDS and args and any(a.endswith(".unity") for a in args) and \
                (is_scene(args[-1]) or "Assets" in args[-1]):
            decide("deny", scene_msg)
        if name in MOVE_CMDS and any(is_scene(a) for a in args):
            decide("deny", scene_msg)
        if name in ("sed", "perl", "gsed") and any(a.startswith("-i") or a == "-pi" for a in w[1:]) and \
                any(is_scene(a) for a in args):
            decide("deny", scene_msg)
        if name == "tee" and any(is_scene(a) for a in args):
            decide("deny", scene_msg)
        if re.search(r">>?\s*\S*\.unity\b", part):
            decide("deny", scene_msg)
        if name == "git" and re.search(r"--no-verify\b|core\.hooksPath", part):
            decide("deny", "Bypassing git hooks (--no-verify / core.hooksPath) is not allowed: the Git LFS hooks keep "
                           "binary assets out of plain git. Fix what the hook reports instead.")
        if name == "git" and len(w) > 1:
            sub = w[1]
            rest = w[2:]
            rewrites = (sub in GIT_REWRITE
                        or (sub == "checkout" and not any(a in ("-b", "-B") for a in rest) and rest)
                        or (sub == "reset" and "--hard" in rest)
                        or (sub == "stash" and (not rest or rest[0] in ("push", "pop", "apply", "save"))))
            if rewrites and editor_running():
                decide("ask", f"'git {sub}' can rewrite scene files the open Unity Editor holds, which triggers its "
                              "blocking 'scene changed on disk' dialog. Close the Editor first (or make sure no "
                              "open scene changes), then allow.")


if __name__ == "__main__":
    main()
