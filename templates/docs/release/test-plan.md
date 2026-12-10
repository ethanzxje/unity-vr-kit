# QA test plan — <GAME_NAME>

Run by the `qa-tester` agent (scripted parts) and the user (headset parts, `[Windows]` / `[Quest]`). Every failure →
a row in `docs/game/14-bugs.md` (severity S1–S4) and the bug ID in the result table. Keep one results file per run:
`docs/release/qa-YYYY-MM-DD-<build>.md` with the tables below.

Build under test: version <v> · build number <n> · commit <sha> · target <pcvr | quest>

## 1. Smoke (≈ 10 min, every build)

| # | Check | How | Result |
|---|---|---|---|
| S1 | Build launches to the main menu (Quest: head-tracked frame or loading indicator ≤ 4 s) | launch from the store/adb/exe | |
| S2 | New game starts, first level loads behind a fade | play | |
| S3 | Core action works once (the 30-second loop) | play | |
| S4 | Pause, resume, recenter | menu button / system menu | |
| S5 | Save, quit, continue → same progress | menu | |
| S6 | No errors in the log (Unity log / logcat) | log | |

## 2. Regression (every RC)

- `verify.sh --playmode`: EditMode + PlayMode tests and the scenario list (`SCENARIOS`) → `VERIFY OK`.
- Every bug marked `fixed` since the last RC re-tested → `verified` with the test/scenario name, or reopened.
- Checklist of past S1/S2 bugs: each still fixed.

## 3. Full pass (before submission, per target)

| Area | Checks |
|---|---|
| Levels | every level start to end; checkpoints; fail and retry; no fall-through, no soft-lock |
| Menus | every panel opens; every button reachable by ray and by poke; back/close works |
| Settings | every comfort, graphics, audio, controls, language, accessibility option applies, persists after restart, resets to default |
| Save/load | save at every checkpoint; continue; corrupt/missing save handled; save from the previous release loads |
| Focus and system | Universal Menu / dashboard open mid-play: pauses, keeps rendering, hands hidden, input ignored; resume clean |
| Recenter / tracking | recenter in every scene; seated mode; height calibration; tracking lost and regained |
| Input modes | controllers only; hands only (if supported); switching mid-play; left-handed setting |
| Audio | every bus volume; spatial audio direction correct; no clipping |
| Localization | every language: no missing keys, text fits, fonts render |
| Long session | 45 min continuous play (Quest: OVR Metrics CSV); no memory growth, no thermal drop below the store minimum |
| Edge cases | headset off and on (proximity), controller battery out, app sent to background, low storage message |

## Results

| Area / check | Target | Result (pass / fail / blocked / n/a) | Bug ID | Evidence |
|---|---|---|---|---|

Summary: pass <n> · fail <n> · blocked <n> · open bugs S1 <n> S2 <n> S3 <n> S4 <n>
