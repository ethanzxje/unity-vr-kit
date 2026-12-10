# UI / UX

## Principles

World-space and diegetic first; nothing head-locked except comfort aids; readable at its distance (min text angle
from the `vr-ui` skill); one interaction model per panel (ray far, poke near).

## Screens and panels

| Panel | Opened by | Contents | Input | Placement |
|---|---|---|---|---|
| Main menu | game start | play, continue, settings, credits, quit | ray/poke | in front of the player, 1.5 m |
| Pause | menu button / headset removed / focus lost | resume, recenter, settings, quit | ray | |
| Settings | menu | comfort, graphics, audio, controls, language, accessibility | ray/poke | |

## Onboarding

How the first minutes teach the core interactions (show, do, confirm), with no text walls. Each step has a
completion condition testable by a scenario.

## Accessibility

| Option | Values | Default |
|---|---|---|
| Seated mode / height calibration | | |
| Dominant hand | left / right | right |
| Turning | snap (angle) / smooth (speed) | snap 45° |
| Vignette | off / low / high | low |
| Subtitles | on/off, size | on |
| Color-blind support | | |

## Localization

Languages: <list>. Every player-facing string in a Localization string table (lint CS032); font coverage per language.
