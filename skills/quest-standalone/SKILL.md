---
name: quest-standalone
model: inherit
effort: medium
description: Quest 3/3S standalone (Android) workflow from any OS with a headset on USB/adb — Android player settings for Quest, build an APK with the project's BuildScript (tools/build/build.sh android), install and launch over adb, filter logcat, set and read the refresh rate, capture OVR Metrics Tool CSVs, run the store-relevant runtime checks (launch to a head-tracked frame, pause on input focus lost, recenter, controller ↔ hands) and close [Quest] roadmap lines with evidence. Use when TARGET is quest or both and an item needs the headset, e.g. "run it on the Quest", "build the APK", "frame rate on device", "check the VRCs on device", "[Quest]".
when_to_use: Quest standalone, Android build, APK, adb, install on headset, logcat, OVR Metrics, on-device test, refresh rate on Quest, [Quest], PENDING Quest
---

# Quest standalone (Android over adb)

`<KEY>` = value in `.claude/project.env` (the project profile). Applies when `<TARGET>` is `quest` or `both`.

Check the device first: `${CLAUDE_PLUGIN_ROOT}/tools/machine-role.sh --adb` must print `adb=yes devices=1` (or more).
`adb=no` or `devices=0` → stop, leave the roadmap line `- [ ]` with `PENDING Quest` and the evidence so far, run
skill `handoff`. The user connects the headset, enables developer mode and accepts the USB debugging prompt in the
headset; the agent only checks and reports what is missing.

## 1. Project settings (verify, change only with an approved item)

Source: Meta "Prepare for publish" (developers.meta.com/horizon/documentation/unity/unity-prepare-for-publish/,
updated 2026-04-27) and Unity's Meta Quest build profile defaults (Unity 6 manual, "build-profile-settings").

| Setting | Value |
|---|---|
| Scripting backend / architecture | IL2CPP, ARM64 only (64-bit is VRC.Quest.Packaging.6) |
| Minimum API level | 29; target API: Meta says "Automatic (highest installed)", Unity's profile default is 32 — record which in the decision log |
| Graphics API | Vulkan (required for AppSW, skill `performance`) |
| XR | OpenXR with the Meta Quest feature group; stereo rendering mode Instancing |
| Package name | `<APP_ID>` — never change after the first store upload |
| Texture compression | ASTC (confirm current guidance on developers.meta.com — UNCONFIRMED on a current official page) |
| Manifest | network security configuration present (VRC.Quest.Packaging.4); min/target/compile SDK per "Application Manifests for Release Builds" — confirm the numbers there (UNCONFIRMED) |

Settings change through the Editor API (`unity command script eval` with `PlayerSettings`, or the BuildScript /
Build Profile), never by editing `ProjectSettings/` YAML (skill `unity-authoring`).

## 2. Build, install, launch

```bash
"${CLAUDE_PLUGIN_ROOT}/tools/build/build.sh" android --dev --install   # BUILD OK + installed + launched
adb devices -l                                                          # headset listed as "device"
adb install -r "<BUILDS_DIR>/android/<file>.apk"                        # manual install (keeps data)
adb shell monkey -p <APP_ID> -c android.intent.category.LAUNCHER 1      # launch
adb shell am force-stop <APP_ID>                                        # stop
adb logcat -c && adb logcat -s Unity:V AndroidRuntime:E DEBUG:V         # Unity log + crashes
adb shell pidof <APP_ID>                                                # is it running
```
A platform switch reimports the project (long; the Editor is busy) — do it once per session, not per build.
Crashes, black screens, logs and headset screenshots: meta-vr skill `hz-vr-debug` (`metavr` CLI; `metavr adb` works
without a separate adb install). Manifest and Project Setup Tool fixes: `hz-unity-meta-core-sdk`.

## 3. Runtime checks on the device (store-relevant)

| Check | VRC (Meta, publish-quest-req, updated 2026-11-25) | How |
|---|---|---|
| Head-tracked frame or VR loading indicator within 4 s of launch | Performance.3 | stopwatch from `monkey` launch, logcat timestamp of the first frame log, or video through the headset cast |
| Holds the frame rate (≥ 60 fps interactive, supported refresh rate) | Performance.1 | OVR Metrics CSV over 45 min or the content length (shorter) |
| Pauses when the system asks; resumes cleanly | Functional.2 | open the Universal Menu during play; game pauses on input focus lost |
| Keeps rendering when input focus is lost, hides hands/controllers, ignores their input | Input.4 | same, look at the scene behind the menu |
| Recenter resets forward orientation (local tracking space) | Functional.9 | hold the Meta button / recenter in the system menu |
| Every listed input mode fully playable from launch; switching controllers ↔ hands respected | Tracking.2, Input.7 | put controllers down mid-play (if hands supported) and back |
| APK under 1 GB, each OBB under 4 GB | Packaging.5 | build report size from build.sh |

## 4. Measure

- Refresh rate: set with `OVRPlugin.systemDisplayFrequency`, available rates from
  `OVRManager.display.displayFrequenciesAvailable` (Meta "unity-set-disp-freq", updated 2026-11-08): Quest 3/3S
  72 / 80 / 90 / 120 Hz, 96 / 100 display-dependent; default 72. Record the rate used with every number.
- OVR Metrics Tool (installed on the headset before launching the game): HUD for a quick look; Report Mode CSV for
  evidence. CSVs land in `/sdcard/Android/data/com.oculus.ovrmonitormetricsservice/files/CapturedMetrics/`; it can be
  driven by adb broadcasts (`ENABLE_CSV`, `ENABLE_OVERLAY` — exact intent strings: confirm on
  developers.meta.com/horizon/documentation/native/android/ts-ovrmetricstool/). Pull with
  `adb pull <that folder> <CAPTURES_DIR>/<pass>/quest/`.
- Deeper traces (Perfetto, Unity Profiler over USB): skill `performance` (reading a trace: meta-vr `hz-perfetto-debug`).
- Fixed route per scene as in `performance` §1; lock CPU/GPU levels before comparing builds.

## 5. Evidence and close-out

- Save to `<CAPTURES_DIR>/<pass>/quest/`: OVR Metrics CSVs, `stats.txt` (per view: refresh rate, avg/min FPS,
  stale frames, GPU/CPU level, spacewarp FPS, memory), the VRC check table above with pass/fail, device model and OS
  version (`adb shell getprop ro.build.version.incremental`), build commit.
- Add the numbers to the `<PERF_DOC>` "Measurements" table.
- Tick the `[Quest]` line only with these files; otherwise leave `PENDING Quest` and say what is missing.

## Rules

- Never report on-device numbers or VRC passes you did not measure on a headset.
- Never uninstall the app (wipes saves) or clear its data without asking; `install -r` keeps data.
- Signing: development builds use the debug key; the release keystore is the user's, never committed, never read
  into the conversation (skill `release`).
- Device logs can contain account data: keep excerpts minimal in reports, never commit full logcats.
