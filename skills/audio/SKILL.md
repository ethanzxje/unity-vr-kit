---
name: audio
model: inherit
effort: medium
description: Sound for a Unity VR game — spatial audio (Meta XR Audio SDK or Unity's spatializer), AudioMixer groups and snapshots built by code, the sound list in the audio doc, sourcing with licenses, import settings per platform, voice budget, pooled AudioSources with zero GC, ambience beds, music states, room acoustics, loudness targets and sounds paired with haptics. Use when adding or fixing sounds, music, ambience, the mixer or spatialization, e.g. "add footstep and grab sounds", "music should change in combat", "sounds don't feel 3D", "audio crackles on Quest", "set up the mixer".
when_to_use: audio, sound, sfx, music, ambience, spatial audio, spatializer, mixer, reverb, room acoustics, voice limit, audio import, loudness, sound list
---

# Audio (spatial, budgeted, data-driven)

`<KEY>` = value in `.claude/project.env` (the project profile). Direction, mix, sound list and music cues live in
`<AUDIO_DOC>`; feedback pairings in the feedback matrix of `<GAMEPLAY_DOC>`. Code through `game-feature`
(logic test-first, builders, verify); mixer and prefabs through `unity-authoring`.

## Stack

| Part | Default | Notes |
|---|---|---|
| Spatializer | Meta XR Audio SDK (Project Settings → Audio → Spatializer Plugin = Meta XR Audio); a **Meta XR Audio Source** component next to each 3D `AudioSource` | package install needs the user's OK; Unity's built-in 3D panning is the fallback |
| Acoustics | Shoebox room (`MetaXRAudioRoom…` components, one per scene) or Acoustic Ray Tracing (`MetaXRAcoustic…`) | ray tracing costs more: measure with `performance` before choosing it |
| Mixer | one `AudioMixer` asset with groups Master → Music, Ambience, SFX, UI, Voice; snapshots per game state | exposed parameters for the settings menu volumes |
| Playback | `AudioPlayer` pool (preallocated `AudioSource`s), sounds referenced by ID from a `SoundBank` ScriptableObject | 0 B GC per play |

Component display names and the `MetaXRAudioRoom` / `MetaXRAcoustic` prefixes: Meta XR Audio SDK pages (room acoustics,
basic audio tutorial). Confirm class names, the package id and the installed version with `xr-docs-research`
(grep `Library/PackageCache/`) before writing code against them.

## Steps

1. Fill `<AUDIO_DOC>`: direction, buses and loudness, max voices, sound list (ID, event, spatial, variations,
   source, license, status), music cues. Every player action in the feedback matrix has a sound ID.
2. Sourcing (in order): own recordings/synthesis, CC0 libraries, licensed packs (EULA allows the stores in
   `STORES`), generated audio only with the user's OK. License line in `<REFERENCES_DOC>`; asset row in `<ASSETS_LIST>`.
3. Import settings (dry-run first, `unity command asset set_import_settings`): short SFX → Decompress On Load, PCM or
   ADPCM; long ambience/music → Streaming, Vorbis; force mono for spatialized point sources; sample rate override on
   Quest as `<PERF_DOC>` allows (starting point: 48 kHz → 44.1 or lower only after listening tests).
4. Builder: mixer groups/snapshots (or load the mixer asset and wire it), `SoundBank` asset, pooled `AudioPlayer`
   prefab in `<PERSISTENT_SCENE>`, room acoustics object per level scene.
5. Logic (plain C#, EditMode tests): voice allocation (priority, steal oldest/quietest, never exceed the budget),
   variation picking without repeats (seeded), music state machine (explore / tension / reward, crossfade times from
   `<AUDIO_DOC>`), ducking rules.
6. Bridge: feedback listeners on event channels call `AudioPlayer.Play(id, position)`; no game logic in audio code.
7. Haptics paired with sounds per the feedback matrix (skill `game-feel`); input-side haptics stay behind
   `<INPUT_GATEWAY>` / the haptics API the project uses.
8. Verify: `verify.sh`, a scenario that fires every sound ID once and reads the pool and mixer state, then a headset
   listen (`pcvr-link` / `quest-standalone`) — spatial feel and loudness are headset evidence only.

## Rules

- Every 3D source: spatial blend 1, rolloff curve and max distance set from `<AUDIO_DOC>`; 2D only for UI and
  non-diegetic music.
- No `AudioSource.PlayClipAtPoint` or `new GameObject` per sound in gameplay (allocates); no `GetComponent` per play.
- Music and ambience keep playing across scene loads only through `<PERSISTENT_SCENE>`; fades follow scene fades.
- Pause (focus lost, headset removed, pause menu) pauses or ducks game audio via a snapshot; UI sounds still play.
- Loudness targets are starting points until measured on the headset speakers and headphones; record measured
  values in `<AUDIO_DOC>`.

## Acceptance

| Check | Pass |
|---|---|
| Coverage | every action in the feedback matrix and every row of the sound list has a sound (status `final` by the Polish gate) |
| Voices | scenario stress run: active voices ≤ the budget in `<AUDIO_DOC>`; no voice stolen from Voice/UI groups |
| Clipping | Master peak below 0 dBFS in the stress run (read the mixer meter or a limiter in the chain) |
| GC | 0 B per frame while sounds play (Profiler, 600 frames) |
| Spatial | headset: sources locate correctly left/right/behind/above; no 3D source without the Meta XR Audio Source component (or the chosen fallback) |
| Settings | volume sliders map to the exposed mixer parameters and persist |
| Cost | audio DSP time within `<PERF_DOC>` on the target |
