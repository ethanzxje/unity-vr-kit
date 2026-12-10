# Release checklist — <GAME_NAME> <version>

Created from the unity-vr-kit template (skill `release`). **Delete the sections for stores not in STORES** (and
lines for targets not in TARGET) when copying — `tools/pipeline/status.py --gate` (Gate 5) needs every remaining
line ticked. Tick `- [x]` only with evidence on the line (test name, build report, `docs/captures/…`, CSV path).
`[User]` = only the user can do it (accounts, keys, legal answers, submission).

Release: version <MAJOR.MINOR.PATCH> · build number / versionCode <n> · commit <sha> · date <YYYY-MM-DD>

## Build and version

- [ ] Version and build number set through the BuildScript / PlayerSettings; build number higher than any uploaded build
- [ ] `verify.sh --playmode` → `VERIFY OK` on the release commit
- [ ] Windows build: `tools/build/build.sh windows` → `BUILD OK`, size and warnings recorded
- [ ] Android build: `tools/build/build.sh android` → `BUILD OK`, APK under 1 GB, each OBB under 4 GB (VRC.Quest.Packaging.5)
- [ ] Development-only code paths, debug menus and cheats off in the release build; telemetry off unless the privacy policy covers it
- [ ] [User] Release signing done by the user; keystore and passwords not in the repo
- [ ] [User] Git tag `v<version>` on the release commit

## QA (docs/release/test-plan.md)

- [ ] Smoke pass on every target
- [ ] Regression: scripted scenarios + checklist green
- [ ] Full pass on every target, results table in `docs/release/`
- [ ] 0 open S1 and S2 bugs (or S2 signed off by the user as known issues, listed here)

## Performance

- [ ] Every scene on the route within `docs/game/09-performance.md` budgets on reference and minimum hardware
- [ ] [Quest] 45-minute run (or content length) ≥ 60 fps interactive with OVR Metrics CSV (VRC.Quest.Performance.1)
- [ ] [Windows] Link run on the minimum PC: 0 missed frames on the route, ASW not engaged in gameplay
- [ ] 0 B GC per frame in gameplay (Profiler capture)

## Store compliance — Meta Quest (meta-quest)

Source: developers.meta.com/horizon/resources/publish-quest-req/ (updated 2026-11-25); check each VRC page.

- [ ] [Quest] Performance.3: head-tracked graphics or VR loading indicator within 4 s of launch
- [ ] [Quest] Functional.2: pauses on input focus lost, resumes on input focus acquired
- [ ] [Quest] Input.4: keeps rendering with the Universal Menu open, hands/controllers hidden or idle, their input ignored
- [ ] [Quest] Functional.9: recenter resets forward orientation (Local tracking space)
- [ ] [Quest] Tracking.2 / Input.7 / Input.8: every listed input mode playable from launch; controller ↔ hands switch; system gesture reserved
- [ ] Packaging.4 / Packaging.6: supported SDK and engine, network security config, 64-bit (ARM64)
- [ ] Packaging.1: manifest passes the upload check (min/target SDK per Meta "Application Manifests for Release Builds")
- [ ] Security.1 (Recommended): entitlement check within 10 s of launch, if the game uses the Platform SDK
- [ ] Privacy.1–5: privacy policy URL — data collected, use, deletion requests
- [ ] [User] Age-group self-certification (13+ / Mixed Ages / under 13) and IARC questionnaire
- [ ] Tracking.1: sitting / standing / roomscale metadata matches the game
- [ ] Every other VRC on the list read and marked pass / not applicable in `docs/release/vrc-self-check.md`

## Store compliance — Steam (steam)

Figures from search summaries of partner.steamgames.com — confirm on the live pages before ticking.

- [ ] Capsules: header 920×430, small 462×174, main 1232×706, vertical 748×896 (from game captures/key art)
- [ ] ≥ 5 screenshots, ≥ 1920×1080, 16:9, real gameplay
- [ ] ≥ 1 trailer, one marked gameplay (≤ 1920×1080, 30/60 fps, .mov/.wmv/.mp4)
- [ ] VR support flags, input and play-area tags set (read the current Steamworks VR docs)
- [ ] [User] "Coming Soon" page live ≥ 2 weeks before release
- [ ] [User] Store page submitted for review (~3–5 business days) before the build review (~1–5 days)
- [ ] [User] Release date fixed (locked within 14 days of release)

## Store page and marketing assets

- [ ] Short and long description, features, comfort rating, play modes (seated/standing/roomscale), input modes — every claim true in this build
- [ ] System requirements from the performance doc minimum hardware
- [ ] Screenshots and trailer captured from the game, saved in `docs/captures/store/`
- [ ] Localized store text for every shipped language

## Legal

- [ ] Privacy policy published (URL in the store listing), matches what the build collects
- [ ] Every asset in `docs/game/13-assets-list.md` `final` with a license; credits screen lists the ones that require attribution
- [ ] Third-party code/tools licenses from `docs/game/12-references.md` honored (notices shipped where required)
- [ ] [User] EULA / terms decided (store default or custom)

## Submission

- [ ] [User] Build uploaded to every store in STORES with release notes
- [ ] [User] Submitted for review; reviewer feedback answered (each item → bug or fix, recorded here)

## Launch day

- [ ] [User] Released on every store
- [ ] Smoke test of the store-downloaded build on every target
- [ ] Support contact and feedback channel listed on the store page

## Post-launch

- [ ] Triage cadence set (daily in launch week, then weekly): reviews, crashes, support → `docs/game/14-bugs.md`
- [ ] Patch 1 scope written in the roadmap (Phase 6)
