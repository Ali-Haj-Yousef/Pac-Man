*This project has been created as part of the 42 curriculum by ahaj-you, nel-majz.*

# Pac-Man

## Description

A complete Pac-Man in Python: eat every dot of a maze while four ghosts
hunt you, over 10 levels, with a time limit, super-pacgums, persistent
highscores, menus and a cheat mode for reviewers. The mazes come from an
external A-Maze-ing package. The game logic is object-oriented, has no
graphics code and is covered by tests; drawing uses pygame, restricted
to calls that have an MLX equivalent.

## Instructions

Requirements: Python 3.10 or later and [uv](https://docs.astral.sh/uv/)
(`curl -LsSf https://astral.sh/uv/install.sh | sh`).

| Command | What it does |
|---|---|
| `make install` | create `.venv` and install everything |
| `make run` | play (`make run CONFIG=other.json` for another config) |
| `make debug` | run under `pdb` |
| `make lint` / `make lint-strict` | flake8 and mypy |
| `make test` | unit tests |
| `make package` | build `dist/pac-man/` and its zip |
| `make clean` / `make fclean` | remove caches and builds / also `.venv` |

With the virtual environment active (`source .venv/bin/activate`) the
game also starts as `python3 pac-man.py config.json`. It takes exactly
one argument, a `.json` file.

### Controls

| Key | Action |
|---|---|
| Arrows / WASD | move (a turn pressed early is remembered) |
| P / Esc | pause, resume |
| Enter / Backspace | select / delete a letter of your name |
| C | cheat mode on/off |

### Cheat mode (press C during a game)

| Key | Cheat | Useful to test |
|---|---|---|
| I | invincibility (ghosts and timer take no life) | anything, calmly |
| F | freeze the ghosts | movement, eating |
| B | speed boost | clearing a level |
| N | win the current level | progression, victory screen |
| L | extra life | lives display |
| T | 30 more seconds | the timer |
| K | lose a life | respawn, game over screen |

Turning cheat mode off turns every cheat off. Scores made with cheats
can still be saved, so that the highscore system can be reviewed.

## Configuration

JSON where lines starting with `#` (or `//`) are comments. Every key is
optional. A wrong type gives the default, an out-of-range value is
clamped, unknown keys are ignored; each problem prints a message. A
missing or broken file means all defaults: the game still starts.

| Key | Default | Range | Meaning |
|---|---|---|---|
| `highscore_filename` | `highscores.json` | non-empty | score file |
| `seed` | 42 | integer >= 1 | maze of level 1 |
| `lives` | 3 | 1 to 9 | lives per game |
| `level_max_time` | 90 | 10 to 600 | seconds per level |
| `pacgum` | 0 | 0 to 2000 | pacgums per level, 0 = every corridor |
| `points_per_pacgum` | 10 | 0 to 100000 | |
| `points_per_super_pacgum` | 50 | 0 to 100000 | |
| `points_per_ghost` | 200 | 0 to 100000 | |
| `player_speed` | 6.0 | 1 to 20 | cells per second |
| `ghost_speed` | 4.0 | 1 to 20 | cells per second |
| `frightened_time` | 7.0 | 1 to 60 | seconds ghosts are edible |
| `ghost_respawn_delay` | 5.0 | 1 to 60 | seconds before a ghost returns |
| `levels` (or `level`) | 10 x 20x15 | width 14-50, height 10-40 | list of `{"width", "height"}` |

Fewer than 10 levels: the last one is repeated. Below 14x10 the maze
package cannot draw its "42", hence the minimum.

## Highscore

Stored as `{"highscores": [{"name": "ALICE", "score": 1230}]}`.

- Top 10, loaded at start, saved at the end of a game, shown in the menu.
- Names: up to 10 letters, digits or spaces; empty becomes `PLAYER`.
- On a tie the older score stays above.
- Location: next to the config file; the packaged game uses the user's
  data folder (see `INSTRUCTIONS.txt`).
- A missing file is an empty table; a broken file or entry is reported
  and skipped.

Why: JSON is readable and easy to check during a review. Saving writes a
temporary file and then replaces the old one, so an interrupted save
cannot destroy the scores.

## Maze Generation

We use `mazegenerator` 2.1.0 (`vendor/`), unmodified:

```python
MazeGenerator(size=(width, height), perfect=False, seed=seed).maze
```

`cells[y][x]` holds wall bits (N=1, E=2, S=4, W=8); 15 is a solid cell
of the "42". Level 1 uses the config seed, later levels a random one.
Only `pacman/grid.py` imports the package, and any failure becomes a
`MazeGenerationError`, shown on screen.

What we adapted to: its README documents other argument names than the
code accepts; it reseeds Python's global `random` (we use our own
generator); it prints warnings (silenced); for even widths the center is
inside the "42" (Pac-Man starts one cell to the left).

## Implementation

- **Maze**: thin walls between cells, used directly from the package.
- **Movement**: a cell plus a `progress` from 0 to 1 towards the next;
  turns happen at cell centers, reversing at any time.
- **Time**: everything comes from `dt`; all game randomness from one
  injected `random.Random`, so tests are reproducible.
- **Collisions**: each frame is cut into steps of at most 0.25 cell, so
  Pac-Man and a ghost cannot pass through each other. They touch below
  0.5 cell.
- **Ghosts**: breadth-first search for real maze distances.

| Ghost | While chasing |
|---|---|
| red | shortest path to Pac-Man |
| pink | aims up to 4 cells ahead of him |
| cyan | at each cell, 50 % chase and 50 % roam |
| orange | chases from far, goes home within 8 steps |

Frightened ghosts turn around, flee at 60 % speed and flash during the
last 2 seconds. An eaten ghost leaves its eyes in its corner and returns
after the configured delay. The four ghosts start moving together.

Choices the subject leaves open: a level is won when all pacgums **and**
super-pacgums are eaten; running out of time costs a life (eaten dots
stay); the name entry is always offered.

Details for each algorithm: [docs/walkthrough.md](docs/walkthrough.md).

### Packaging

`pac-man.spec` (PyInstaller) builds the game folder with `config.json`
and `INSTRUCTIONS.txt`, then zips it. A build runs only on the system it
was made on (and, on Linux, on equal or newer glibc).

To publish: create an itch.io project, set it to restricted or draft,
upload `dist/pac-man-<system>.zip` (or `butler push dist/pac-man
<user>/pac-man:linux`) and mark the platform.

**itch.io page:** https://ali-haj-yousef.itch.io/pac-man (restricted:
unlisted, reachable with this link).

## General Software Architecture

```
pac-man.py            arguments, config, errors -> run_app
pacman/               game logic, never imports pygame
  grid.py             Grid, Direction (only importer of mazegenerator)
  player.py           Player: smooth movement
  ghost.py            Ghost, GhostMode, Personality
  ghost_ai.py         BFS, chase / flee / wander decisions
  game.py             Game: rules, score, lives, levels, collisions
  cheats.py           Cheats switches
  action.py           logical inputs
  config.py           load and validate the config
  highscore.py        HighscoreTable
  paths.py            file locations (sources or packaged)
pacman/render/        everything that uses pygame
  app.py              window, main loop, scene changes
  keys.py             key -> Action
  scenes/             menus, play + pause, end
  game_view.py        draws a running game
  maze_view.py, ghost_view.py, tiles.py, text.py
```

```
App -> Scene -> PlayScene -> Game -> Grid
                    |          |---> Player
                    |          |---> Ghost x4 <- ghost_ai
                    |          '---> Cheats
                    '--> GameView -> MazeView, sprites
```

A scene asks for another screen by setting `self.next`; only
`App.switch()` creates scenes.

## Project Management

The plan was two parallel tracks (engine, and shell: config, highscores,
screens) joined at two milestones: one playable level, then the full game
loop. In practice the parts were built one after the other:

| Member | Parts |
|---|---|
| nel-majz | planning and tooling, maze integration and drawing, Pac-Man movement and rules, timer and levels, config file, highscores, every screen (menus, HUD, pause, name entry) |
| ahaj-you | ghosts and their behaviours, collisions and frightened mode, cheat mode, robustness fixes, packaging, README and project-management documents |
| Both | interfaces agreed before each part, itch.io upload, review of each other's code |

Details, the plan against what happened, decisions, risks and the test
plan are in [docs/project_management/](docs/project_management/).

## Resources

- [Python documentation](https://docs.python.org/3/)
- [pygame documentation](https://www.pygame.org/docs/)
- [The Pac-Man Dossier](https://pacman.holenet.info/) (ghost behaviour)
- [Breadth-first search, Red Blob Games](https://www.redblobgames.com/pathfinding/a-star/introduction.html)
- [PyInstaller manual](https://pyinstaller.org/en/stable/)
- [itch.io butler](https://itch.io/docs/butler/)

### How AI was used

An AI assistant (Claude) was used heavily, and we state it plainly:

- **Planning**: reading the subject, comparing graphics libraries,
  probing the maze package, designing the module layout.
- **Code**: large parts of the engine, config, highscores and screens;
  the ghosts, ghost AI, ghost drawing, cheat mode, robustness fixes and
  packaging script.
- **Tests and documents**: unit tests, this README and the first version
  of the project-management documents.

Following the subject's AI rules, we review and test this code and must
be able to explain and modify all of it.
