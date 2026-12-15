# Team organisation

Members: ahaj-you, nel-majz.

## Who did what

| Area | Owner | Main files |
|---|---|---|
| Planning, interfaces, tooling (Makefile, uv, lint) | ahaj-you | `Makefile`, `pyproject.toml`, `.flake8` |
| Maze integration and drawing | ahaj-you | `pacman/grid.py`, `pacman/render/maze_view.py`, `pacman/render/tiles.py` |
| Pac-Man movement, eating, scoring, timer, levels | ahaj-you | `pacman/player.py`, `pacman/game.py`, `pacman/action.py` |
| Config file | ahaj-you | `pacman/config.py`, `config.json` |
| Highscores | ahaj-you | `pacman/highscore.py` |
| Screens: menus, HUD, pause, end screen, name entry | ahaj-you | `pacman/render/app.py`, `pacman/render/scenes/`, `pacman/render/text.py`, `pacman/render/game_view.py` |
| Ghosts: movement, behaviours, collisions, frightened mode | nel-majz | `pacman/ghost.py`, `pacman/ghost_ai.py`, `pacman/render/ghost_view.py`, collision part of `pacman/game.py` |
| Cheat mode | nel-majz | `pacman/cheats.py`, cheat keys, cheat bar in `pacman/render/scenes/play.py` |
| Robustness fixes (hostile configs, highscore names, no display) | nel-majz | `pacman/config.py`, `pacman/highscore.py`, `pac-man.py` |
| Packaging | nel-majz | `pac-man.spec`, `pacman/paths.py`, `INSTRUCTIONS.txt` |
| README and project-management documents (first version) | nel-majz | `README.md`, `docs/` |
| itch.io upload and download test | both | itch.io page |
| Review of each other's part | both | — |

## How we worked

- **Plan:** two parallel tracks, engine (A) and shell (B), joined at two
  milestones: one playable level, then the full game loop.
- **In practice:** the work was done one part after the other.
  ahaj-you built the engine and the shell (config, highscores, screens)
  first; nel-majz then added the ghosts, the cheat mode, the
  robustness fixes, the packaging and the documents.
- **Handing over:** before the switch, we agreed in writing on what the
  ghosts would plug into: the `GhostMode` and `Ghost` interface, the list
  `game.ghosts`, the collision rule (closer than half a cell), and the
  ghost settings already read from `config.json` (`ghost_speed`,
  `frightened_time`, `ghost_respawn_delay`). A written handover document
  described the code, the decisions and what was left.
- **Decisions:** taken together on the interfaces before each part
  started; recorded in [decisions.md](decisions.md).
- **Disagreements:** none.
