# Analysis and choices

| Choice | Reason | Rejected |
|---|---|---|
| pygame, MLX-equivalent calls only | portable, easy to package | MLX (hard to package), Arcade (heavy) |
| Logic separated from drawing | testable without a window | drawing inside game classes |
| uv with a lock file | same versions everywhere | plain pip |
| Maze cells used directly | simple, matches the wanted look | converting to a tile grid |
| Scenes switched in one place | no circular imports | scenes creating scenes |
| Broken config gives defaults | subject: never stop on it | exit with an error |
| BFS for ghosts | exact and cheap on 50x40 | straight-line distance |
| Small steps per frame | no missed collision | checking once per frame |
| Four ghost behaviours | they do not stack up | one shared behaviour |
| PyInstaller folder build | fast start, editable config | single file |
| Packaged scores in the user folder | install folder may be read-only | next to the executable |
