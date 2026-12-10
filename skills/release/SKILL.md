---
name: release
model: inherit
effort: high
description: Optional last phase — ship a finished Unity VR game and keep it healthy, only when the user decides to release (STORES set): store self-check, release candidate (versioning, builds via tools/build/build.sh, QA test plan with the qa-tester agent, bug triage, store requirements per store: Meta Quest VRCs, Steam store assets and review timing, age rating, privacy policy, store page, trailer and screenshots) and the Phase 6 patch loop. Creates the release checklist and test plan from the kit templates. Use for "prepare the release", "are we ready to submit", "VRC check", "make a release candidate", "store page", "Steam page", "age rating", "ship a patch", "triage launch bugs".
when_to_use: release, ship, launch, release candidate, RC, version number, versionCode, store submission, VRC, Meta Horizon Store, Steam, store page, capsule, trailer, age rating, IARC, privacy policy, QA pass, patch, hotfix, post-launch
---

# Release (self-check → RC → submission → patches)

`<KEY>` = value in `.claude/project.env` (the project profile). Stores: `<STORES>`; targets: `<TARGET>`.
Files: `<RELEASE_DOC>` (from `${CLAUDE_PLUGIN_ROOT}/templates/docs/release/checklist.md`) and
`docs/release/test-plan.md` (from `templates/docs/release/test-plan.md`); copy them when missing and delete the
sections for stores not in `<STORES>`. Gate 5 in `tools/pipeline/status.py` needs every checklist line ticked.

**Optional phase.** Start only when the user decides to release and sets STORES (default `none`). The finished game
is Gate 4 (Polish); nothing here blocks it.

**Verification protocol (store rules change; this skill's figures were read 2026-12 and are a map, not the truth):**
1. Before the self-check, re-read every requirement for every store in STORES on the official pages (Meta docs MCP /
   web fetch through skill `xr-docs-research`; Agent `model: sonnet` for the bulk) — never from memory or this file.
2. Each checklist line gets the source URL and the page's last-updated date; a line without a source is not a check.
3. Each requirement is proven by evidence (a scenario PASS, an OVR Metrics CSV, a capture, a build report), not by
   reading the code; headset items are `[Windows]` / `[Quest]`.
4. Anything the official page does not state clearly → ask the user / the store's support; never assume.
5. Submit only when every line is ticked with source + evidence and the user has reviewed the list.

**The user's actions, never the agent's:** store accounts and sign-ins, payments, signing keys/keystores (never
committed, never read into the conversation), age-rating and legal answers, pressing "submit"/"release". The agent
prepares everything, checks it, and lists what the user has to do.

## 1. Versioning

- Version `MAJOR.MINOR.PATCH` (semver: patch = fixes only, minor = content/features, major = save-incompatible).
- Build number / Android `versionCode`: integer that only ever increases, one per uploaded build (stores reject a
  reused or lower one). Set both through the BuildScript / `PlayerSettings`, never by editing `ProjectSettings/` YAML.
- Release candidate = a build from a clean, committed tree; the git tag `v<version>` is created only when the user
  asks. Record version, build number, commit and build sizes in `<RELEASE_DOC>`.

## 2. Store self-check (first step of the Release phase)

Run the store section of `<RELEASE_DOC>` early: each failing line becomes a bug in `<BUGS>` (S1 if it blocks
submission) or a roadmap item. On-device checks are skill `quest-standalone` §3; PC checks skill `pcvr-link`.

## 3. Release candidate

1. `verify.sh --playmode` → `VERIFY OK`; `status.py` shows 0 open S1.
2. Builds per target: `"${CLAUDE_PLUGIN_ROOT}/tools/build/build.sh" windows` / `android` (release, not `--dev`) →
   `BUILD OK`; sizes and warnings into `<RELEASE_DOC>`.
3. QA with the `qa-tester` agent from `docs/release/test-plan.md`: smoke → regression → full pass per target. It
   writes bugs to `<BUGS>` and results to `docs/release/`. Headset parts are `[Windows]` / `[Quest]` — done by the
   user or on the right machine, never assumed.
4. Triage: S1 fix now; S2 fix before submission or the user signs it off as known issue; S3/S4 → patch backlog. Each
   fix gets the test that would have caught it, then a new RC (new build number) and a smoke + regression re-run.
5. Performance on min spec per target (skill `performance`), 45-minute run on Quest.
6. Store page, rating, privacy, assets (below); then submission by the user.

## 4. Store requirements

**meta-quest** — Virtual Reality Checks: developers.meta.com/horizon/resources/publish-quest-req/ (updated
2026-11-25; Meta says its test plans there are slightly out of date — the per-VRC pages are the reference, pattern
`/horizon/resources/vrc-quest-<category>-<n>/`). Categories: Packaging, Audio, Performance, Functional, Security,
Tracking, Input, Asset, Ads, Accessibility, Streaming, Privacy, Content, Publishing; each VRC Required or Recommended.
Implementation help (meta-vr plugin; the official VRC pages stay the reference): `hz-unity-platform-sdk` (entitlement
check, achievements, leaderboards, IAP, age category, in Unity C#), `hz-store-submit` (build validation,
store-readiness, assets, upload, submission tracking — uploads and submission are the user's).

| VRC | Requirement (summary) |
|---|---|
| Performance.1 | interactive ≥ 60 fps at 72/80/90/96/100/120 Hz (96–120 not on every device); loading/fades exempt; AppSW may halve where motion vectors exist; test 45 min or content length with OVR Metrics |
| Performance.3 | head-tracked graphics or a VR loading indicator within 4 s of launch |
| Functional.2 | single-player pauses when the OS asks (pause on input focus lost, resume on acquired) |
| Functional.9 | user can reset forward orientation in Local tracking space |
| Input.4 | focus lost: keep rendering, hide hands/controllers (or idle at sides), ignore their input |
| Input.7 / Input.8 | respect switching controllers ↔ hands; reserve the system gesture |
| Tracking.1 / Tracking.2 | sitting/standing/roomscale metadata; every listed input mode fully playable from launch |
| Packaging.4 / .5 / .6 | supported SDK/engine + network security config; APK under 1 GB, OBB under 4 GB each; 64-bit |
| Security.1 | entitlement check within 10 s — Recommended; Functional.12 (multiple entitled users) Required |
| Privacy.1–5 | privacy policy URL: what is collected, how it is used, how to request deletion |

Min/target SDK numbers: confirm on Meta "Application Manifests for Release Builds" (UNCONFIRMED here). Age: Meta
age-group self-certification (13+, Mixed Ages, under 13) plus the IARC questionnaire are required; under-10 users
blocked; Mixed Ages + Platform SDK features need the Get Age Category API
(developers.meta.com/horizon/resources/age-groups/, updated 2026-10-28). PC VR on the Meta store
(`meta-pcvr`): check its own requirements on developers.meta.com before starting — not covered here.

**steam** — from search summaries of partner.steamgames.com pages (the site was not reachable when this was
written): confirm every figure on partner.steamgames.com/doc/store before relying on it.
- Capsules: header 920×430, small 462×174, main 1232×706, vertical 748×896; screenshots ≥ 5, ≥ 1920×1080, 16:9,
  real gameplay; ≥ 1 trailer, one marked gameplay, up to 1920×1080, 30/60 fps, .mov/.wmv/.mp4.
- Timing: "Coming Soon" page live ≥ 2 weeks before release; store page review ~3–5 business days (submit ~7 days
  before it should go live); build review ~1–5 days; store page before the build; release date locked within 14 days.
- VR flags/tags and library assets: UNCONFIRMED — read the Steamworks docs.

## 5. Store page and assets

- Copy: short and long description from `<CONCEPT_DOC>` (pitch, pillars, comfort rating, play modes seated/standing,
  input modes), features list, system requirements from `<PERF_DOC>` min hardware — every claim must be true in the RC.
- Screenshots and trailer captured from the game (XR captures / headset recordings), never mock-ups presented as
  gameplay; sizes per store above. Captures go to `<CAPTURES_DIR>/store/`.
- Legal: privacy policy (even if nothing is collected, say so), third-party licenses and credits from
  `<ASSETS_LIST>` and `<REFERENCES_DOC>`, EULA if the user wants one.

## 6. Live and patches (optional Live phase)

- Weekly triage (or daily in launch week): store reviews, crash reports, support mail → rows in `<BUGS>` with
  severity; reproduce before fixing.
- Patch = branch from the release commit or main as the user decides; fixes with their tests; `VERIFY OK`; new build
  number; QA smoke + regression; changelog entry for the store; submission by the user.
- Save-data changes: versioned migration with a test that loads the previous release's save (skill `game-feature`).

## Rules

- Never upload, submit, sign or pay; never commit keystores, passwords, API keys or store credentials.
- Never tick a store check from memory: each line names its evidence (capture, CSV, test name, build report).
- Facts above carry their source and date; re-check pages older than ~3 months before a submission and update this
  skill's numbers in the project's `<RELEASE_DOC>` notes, not from memory.

## Done

`<RELEASE_DOC>` fully ticked with evidence, QA results in `docs/release/`, 0 open S1/S2 (or S2 signed off by the
user), builds and sizes recorded, the user's submission steps listed in the reply.
