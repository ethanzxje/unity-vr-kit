# Performance budgets (always on)

Budgets are per target; numbers are measured on the reference hardware (skills `pcvr-link`, `quest-standalone`,
`performance`), never estimated. Frame budget = 1000 / REFRESH_HZ ms.

## Targets

| Target | Reference hardware | Min hardware | Refresh rate | Frame budget |
|---|---|---|---|---|
| pcvr | <GPU, CPU> | <GPU> | <Hz> | <ms> |
| quest | Quest 3 | Quest 3S | <Hz> | <ms> |

## Budgets

| Item | pcvr | quest | Measured by |
|---|---|---|---|
| App GPU time | | | Link Performance HUD / OVR Metrics Tool |
| Main thread CPU | | | Unity Profiler (development build) |
| Draw calls per eye (view) | | | `UnityStats` / Frame Debugger |
| Triangles in view | | | |
| GC allocation per frame in gameplay | 0 B | 0 B | Profiler |
| Texture memory | | | Memory Profiler |
| Load time to first interactive frame | | | stopwatch in the scenario |
| Build size | | | build report |
| Physics step cost | | | ProfilerMarker |

## Measurements

| Date | Build | Target | Scene / view | GPU ms | CPU ms | Missed frames | Evidence |
|---|---|---|---|---|---|---|---|
