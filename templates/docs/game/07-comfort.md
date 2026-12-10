# Comfort (always on — blocking rules)

Comfort rating aimed for: Comfortable | Moderate | Intense. Any change that crosses a limit below needs a decision
log row and a playtest comfort survey.

## Hard rules

- The game never moves or rotates the camera rig against the player's intent (no cutscene pulls, bobbing, shake,
  roll/pitch of the view).
- Scene changes, teleports and loads happen behind a fade (duration below).
- Horizon stays level; acceleration is short or absent.
- The player can always pause, recenter and open comfort settings.

## Limits

| Parameter | Value | Unit | Why / source |
|---|---|---|---|
| Max smooth locomotion speed | | m/s | |
| Max acceleration | | m/s² | |
| Snap turn angle | 45 | ° | |
| Smooth turn speed (if offered) | | °/s | |
| Fade duration (out / in) | 0.2 / 0.2 | s | |
| Vignette start speed | | m/s | |
| Physics hand ghost / release separation | | mm | |
| Min distance of UI / text | | m | |

## Comfort survey

Every playtest round asks the comfort questions from skill `playtest` and records the results in the session notes.
