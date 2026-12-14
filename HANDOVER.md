# Handover: Pac-Man (42 curriculum project, Python + pygame)

> Written from the full planning/coding conversation. Describes the code as it is in the repository (the user's copy was checked against the assistant's working copy: same logic, formatting differences only).

---

## 1. Summary

This is a two-person 42 school project: recreate Pac-Man in Python with OOP, a simple graphics library (pygame, restricted to MLX-equivalent functions), a JSON config file, an **external** maze generator package written by another group, persistent highscores, menus, a cheat mode, and a build published on itch.io (or similar), plus project-management documents and a detailed README. **Done:** maze generation and drawing, smooth Pac-Man movement, eating and scoring, level timer and lives, 10+ levels with per-level maze sizes, the config file loader, persistent top-10 highscores, and every screen (main menu, highscores, instructions, game with HUD, pause, game over / victory with name entry). **Not done:** ghosts, cheat mode, packaging, README, project-management docs.

---

## 2. Goal and scope

### End goal / definition of done
A complete, playable Pac-Man that satisfies the subject (`pacman_subject.md`, v1.5, stored in the claude.ai Project "PacMan"):
- Launch: `python3 pac-man.py config.json` (**exactly one argument**; any error → clear message, **never a traceback**).
- Game loop: **Main Menu → start game → Win or Lose → Enter name for highscore → back to Main Menu** (implemented).
- Passes `make lint` (flake8 + mypy with the subject's flags) and ideally `make lint-strict` (both pass now).
- Built and installable from a public platform (itch.io / Steam) as a free, unlisted/private build; packaging script/spec at the repo root; must be regenerable during review.
- README with all required sections (see §7, "README checklist").
- A project-management subdirectory with evidence (timeline, Kanban, risks, team org, test plan…).
- Both team members can explain every part of the code (peer review includes a live "recode" of a small change).

### In scope (from the subject)
- Maze from the assigned A-Maze-ing package (`mazegenerator`), used **as-is**, `PERFECT=False`.
- Level 1 uses a fixed seed; later levels random. **At least 10 levels**. Each level has a time limit.
- Pacgums in most corridors; super-pacgums in the 4 corners; **4 ghosts, one per corner**; player starts in the middle.
- Player: 4 directions (arrows or WASD), 3 lives, loses a life when touched by a ghost, respawns in the middle, game over at 0 lives, wins a level when all pacgums are eaten, wins the game after all levels.
- Ghosts: move autonomously, chase when not edible (behavior is our choice), flee when edible, respawn in their corner after a while when eaten (e.g. 5–10 s).
- Scoring: +X pacgum, +Y super-pacgum, +Z ghost; score never decreases.
- Pause/resume; HUD; main menu; pause menu; game over and victory screens with name entry.
- Highscores: persistent, robust to file errors, names max 10 chars (alphanumeric + spaces), non-negative integer scores, top 10, loaded at start / saved at end, shown in the main menu.
- Config: JSON **with `#` comment lines**; unknown keys ignored; invalid values clamped to safe defaults with a logged message; the config **will be edited during the defense**.
- Cheat mode for reviewers (suggested: invincibility, level skip, ghost freeze, extra lives, speed boost).

### Out of scope / explicitly not wanted
- Writing our own maze generator (forbidden).
- Modifying the `mazegenerator` package (forbidden; it is reinstalled during review).
- Graphics functions with **no MLX equivalent** (subject rule). In practice: **no `pygame.draw.*`, no `pygame.transform.rotate/scale`, no `pygame.mixer` (sound), no sprite groups / collision helpers**.
- Optional polish that can be cut: outline-style "classic" walls, distinct ghost personalities, animations beyond the chomp, sound.

### Constraints and preferences stated
- Python ≥ 3.10; flake8 clean; mypy clean with type hints everywhere; PEP 257 docstrings (Google style used); try/except + context managers; no crashes.
- Package manager: **uv**. Graphics: **pygame** (chosen after comparing MLX and Arcade, see §5).
- Team of 2. Work split: **Person A = game engine** (logic: movement, ghosts, collisions, cheats), **Person B = shell** (config, highscores, UI, packaging, docs). Current agreement: the user has done the engine work so far **and** the config/highscores/screens; **the teammate takes over next with ghosts and cheat mode**. Packaging, README and PM docs: to be divided between them (not decided yet).
- No deadline was given.
- The user wants code they can explain at the defense; explanations per file/method; small private helper functions to keep functions short.

---

## 3. Background and key context

### Definitions
| Term | Meaning here |
|---|---|
| Cell | One square of the maze as produced by `mazegenerator`. Positions are `(x, y)` = (column, row); y grows **downward**. |
| Wall bits | Each cell is an `int` 0–15: **N=1, E=2, S=4, W=8**; bit set = wall on that side. |
| Closed cell / "42" block | Value **15** (all four walls). The package draws a "42" pattern of such cells in the maze center; they are solid and unreachable. Drawn as blue squares. |
| Pacgum / super-pacgum | Small dot / power pellet (the original "energizer"), placed in the 4 corners. |
| `dt` | Delta time: seconds since the previous frame (~0.0167 at 60 FPS). |
| `progress` | 0.0–1.0 fraction of the way from a character's current cell to the next one (smooth movement). |
| Action | A logical input (`Action.UP`, `CONFIRM`, `PAUSE`, `DELETE`…). Key codes are turned into actions in one place (`render/keys.py`); the rest of the code only sees actions. |
| Headless | Running/testing game logic without a window (the logic never imports pygame). |
| Buffered turn | The player can press a direction before reaching an intersection; it is stored in `Player.next_direction` and Pac-Man turns as soon as that way is open (checked at each cell center). Central to how movement feels; keep it working when changing `Player.advance`. |
| `make_grid` / `LevelProvider` | The function `Game` calls to get the maze of each level (`LevelProvider = Callable[[int], Grid]`). `Game` never generates mazes itself: `pac-man.py` passes a `make_grid` that uses the config's size and seed, and tests pass one returning a small hand-made maze. |
| `GameStatus` | The game's state: `PLAYING`, `LEVEL_WON`, `GAME_OVER`, `VICTORY`. `Game.update` only runs while `PLAYING`; the play scene reacts to the other three (banner, next level, end screen). Ghost collisions must go through `_lose_life()` so `GAME_OVER` is set correctly. |
| MLX-equivalent | The subject's rule that every graphics function used must have an equivalent in the MLX library. It explains choices that otherwise look odd (circles drawn pixel by pixel, no `pygame.draw`). The full mapping is in the table below. |
| Recode | The step of the 42 defense where a reviewer asks for a small live change to the code (a behavior, a display, a data structure). Both members must be able to do it on any part of the project. |
| **Scene** | One screen of the program (main menu, highscores, instructions, game, pause, end screen). Each scene is a class with the same four methods: `handle_key` (react to a key), `update(dt)` (advance time), `draw(screen)` (draw itself) and `window_size()` (size it needs). Only one scene is active at a time. A scene asks to change screen by setting `self.next` to a `Next` value (e.g. `Next.PAUSE`); `App.switch()` in `render/app.py` then builds the new scene. Scenes never create or import each other. |
| `Next` | Enum of possible screen changes: `MAIN_MENU, NEW_GAME, HIGHSCORES, INSTRUCTIONS, PAUSE, RESUME, END, QUIT`. |
| `AppContext` | A small object created once in `pac-man.py` and given to every scene: the config, the highscore table, the highscore file path, a function that creates a new `Game`, and the text drawer. |
| HUD | The strip above the maze showing score, level, lives and time. |
| Banner | A message drawn over the game for 1.5 s ("LEVEL 1 COMPLETE!", "GAME OVER") while the game is frozen. |

### The assigned maze package: `mazegenerator` 2.1.0
- File: `vendor/mazegenerator-2.1.0-py3-none-any.whl` (committed; installed by `make install` via `[tool.uv.sources]`).
- Real API (verified by reading its source and running it):
  ```python
  from mazegenerator import MazeGenerator
  gen = MazeGenerator(size=(width, height), perfect=False, seed=42)
  cells = gen.maze   # property, list[list[int]], indexed cells[y][x]
  ```
- `seed > 0` → reproducible maze; `seed <= 0` → random. `entry`, `exit`, `shortest_path` exist but are irrelevant. A 60×40 maze takes ≈ 0.01 s.
- **Quirks found (all verified by running the package):**
  1. **Its README is wrong**: `MazeGenerator(width=…, height=…)` raises `TypeError`; you must pass `size=(w, h)`. Its README also says `maze_entry` is `(row, col)`; the code uses `(x, y)`.
  2. **It reseeds Python's global `random`**. Game randomness must use its own `random.Random()` instance (it does).
  3. **Crashes on bad input**: size 0 or negative → `IndexError`; non-int seed → `TypeError`. `(1,1)` and `(1,5)` work.
  4. **Prints to stdout**: below **14×10** it prints a warning and omits the "42". The call is wrapped in `contextlib.redirect_stdout`; the config enforces ≥ 14×10.
  5. **Center cell can be inside the 42**: open for odd widths; a 15-block for even widths (e.g. 20×15 → center (10,7) blocked).
  6. **Always exactly 2 dead ends**, both inside pockets of the "2" of the 42 pattern (pattern-relative cells (5,1) and (5,3)).
- Guarantees verified: all non-42 cells are connected (7 sizes × 59 seeds); wall bits consistent on both sides of every edge; outer border always closed; walls facing a 42 cell are also set on the neighbor's side (472 mazes) → **`has_wall` alone is enough to block movement**; the 4 corner cells are always open.
- Player-start test: 3,393 mazes (all sizes 2..40 × 2..30, seeds 1, 42, 7). Where the center was blocked (882 mazes), the cell **to the left** was open every time (right only 462 times), and every open cell was reachable from it. Reason: the middle column of the 42 pattern is always empty.

### MLX-equivalence rule — how the pygame calls used map to MLX
| pygame call used | MLX equivalent |
|---|---|
| `pygame.display.init()` / `set_mode` | `mlx_init` / `mlx_new_window` |
| `pygame.display.get_desktop_sizes()` | `mlx_get_screen_size` |
| `pygame.Surface(...)` (incl. `SRCALPHA` for transparency) | `mlx_new_image` |
| `Surface.fill`, `Surface.set_at` | writing pixels into an image buffer / `mlx_pixel_put` |
| `target.blit(img, pos)` | `mlx_put_image_to_window` |
| `pygame.font.Font(None, size).render` + blit | `mlx_string_put` |
| `pygame.display.flip()` | (MLX shows immediately) |
| `pygame.event.get()` (KEYDOWN incl. `event.unicode`, QUIT) | key hooks / destroy hook |
| main loop + `Clock.tick` | `mlx_loop_hook` + timing |
Shapes (dots, Pac-Man) are drawn **pixel by pixel with `set_at`**; walls are thin filled rectangles blitted; the pause overlay is a semi-transparent image blitted over the game.

### Original arcade rule (general knowledge, not looked up)
A level ends when all 240 dots **and** the 4 energizers are eaten. Our rule (both sets empty) matches it.

### Stakeholders
- The user (42 login unknown — needed for README line 1).
- The teammate (login unknown), who continues with ghosts and cheat mode.
- Peer reviewers (reinstall the maze package, edit the config, ask for a small recode).
- The other group who wrote `mazegenerator` (no contact given).

---

## 4. What has been done

In the order the work happened.

### Planning
- Read the subject; plan: agree on interfaces first, then two parallel tracks (A: engine; B: shell), with milestones M1 (one playable level) and M2 (full game loop). Both milestones are now reached (except ghosts).
- Inspected the `.whl`: unpacked, read the source, ran it over many sizes/seeds/bad inputs → quirks in §3.
- Compared graphics libraries (MLX, pygame, Arcade) → pygame.

### Tooling and first rendering
- `Makefile`, `pyproject.toml`, `.flake8`, `.gitignore`; verified all make rules.
- Renderer first built for a **tile grid** (`(2w+1)×(2h+1)`); **reversed** to the **thin-wall cell grid** after the user showed the look they wanted (thin walls, one dot per cell, solid blue "42").

### Grid cleanup and game skeleton
- Maze generation merged into `grid.py` (`Grid.generate`), output validation removed, `can_move` simplified.
- `action.py`, `player.py`, `game.py` skeleton, first tests; player start = center, else center-left.

### Movement and integration
- Smooth movement `Player.advance()`; eating/scoring/level win (eating loop written by the user); `Game.next_level()`; the first game window (Pac-Man sprite, key mapping). User played it on a real screen: works as expected.

### Timer and loop refactor
- Level timer + `_lose_life()` (timeout costs a life). The window loop was split into small helpers (behavior proven identical with a fixed fake clock).

### Config file
- `pacman/config.py` + a fully commented `config.json` (10 levels from 20×15 to 29×19); per-level maze sizes; ghost settings added to `GameSettings` for the teammate; `pac-man.py` reads the config; Ctrl+C handled without traceback.

### Highscores
- `pacman/highscore.py`: top-10 table, name rules, robust load, safe save (temporary file + replace).

### Screens (scenes)
- Scene system (`pacman/render/scenes/`), `render/app.py` rewritten as the scene switcher, `render/game_view.py` (game drawing moved out of the old app), `render/text.py`, in-window HUD, pause overlay, banners, end screen with name entry; `DELETE` action for Backspace. Fixed the cell-size computation after the window is open (§9).
- Verified with a scripted headless run through every screen (menu → highscores → instructions → game → pause → resume → game over → name typed → saved → main menu shows it), plus the level-complete and victory paths. The user then ran it: works.

### How verification is done (reusable)
- **Unit tests** (88, `make test`): tiny hand-made mazes for game logic (`Grid([[9, 1, 3], [8, 0, 2], [12, 4, 6]])`), temporary files (`tmp_path`) and captured stderr (`capsys`) for config and highscores.
- **Headless scripted runs** (not in the repo; recreate if needed): `SDL_VIDEODRIVER=dummy`; patch `pygame.display.get_desktop_sizes` (e.g. `[(1920, 1080)]`); drive `App.frame(screen, 0.016)` in a loop with a fixed `dt`; post `pygame.event.Event(pygame.KEYDOWN, key=..., unicode=...)` on chosen frames; save screenshots with `pygame.image.save(screen, path)`.
- **Package probing**: scripts generating hundreds of mazes to check connectivity, wall consistency, center/left/right, dead ends.

---

## 5. Decisions made

| Decision | Rationale | Alternatives considered / rejected |
|---|---|---|
| **pygame**, restricted to MLX-equivalent calls | Easy PyInstaller packaging, good docs, works everywhere; low-level API maps onto MLX | **MLX** (X11-bound, hard to package). **Arcade** (needs OpenGL 3.3+, heavy ~43 MB wheel, extra packaging config, most of its features have no MLX equivalent) |
| All pygame code under `pacman/render/` (incl. scenes); game logic never imports pygame | Headless tests; MLX subset auditable | Mixing drawing into game classes |
| **uv**, lockfile committed; wheel in `vendor/` via `[tool.uv.sources]` | Reproducible installs; reviewers reinstall the package | pip/venv |
| `package = false` + pytest `pythonpath = ["."]` | It's an app; tests can still import `pacman` | Installing the project as a package |
| Keep the name **`pac-man.py`** | Subject's launch command | `pac_man.py` (tried, reverted) |
| **Thin-wall cell grid** (use the package's cells directly) | Matches the wanted look; no conversion; bit logic hidden in `Grid` | **Tile grid `(2w+1)×(2h+1)`** — built first, **reversed** |
| Generation inside `grid.py` (`Grid.generate`); `Grid(cells)` kept for tests | One place for the maze; tests build small grids by hand | Separate `maze_adapter.py` (**deleted**) |
| No validation of the package's output; size check (≥ 2×2) + try/except | Output verified on hundreds of mazes; subject still requires handling failure | Shape/value checks (**removed**) |
| `can_move` = `not has_wall`; `is_blocked` kept for dots, start, drawing | Package guarantees closed borders and walls around 42 cells | Checking `is_blocked` in `can_move` (**removed**) |
| Player start: center, else center-left, else first open cell (safety net) | Verified on 3,393 mazes | BFS to nearest open cell |
| `Game` receives `make_grid(level)` | Real game: config seed for level 1, random after; tests inject tiny mazes | `Game` calling `Grid.generate` itself |
| `GameSettings` frozen; state on `Game` | Rules read-only; bugs fail loudly | Mutable settings |
| New `Player` per level / per life lost | Resets everything in one line | Mutating the old player |
| **Smooth movement**, turns at cell centers, reverse anytime, buffered turn | User requirement; classic feel | Cell-to-cell jumps |
| `Player.advance()` returns all cells reached | Large `dt` can cross several cells; `Player` knows nothing of score/dots | Checking only the final position |
| Level won when pacgums **and** super-pacgums are empty | Matches the original arcade | Pacgums only |
| `next_level` uses `>=` | Defensive (can't be skipped) | `==` (suggested by the user; `>=` kept) |
| **Timeout costs a life** (Pac-Man back to start, timer reset, eaten dots stay) | Fair; same helper as ghost collisions | Restart level with dots; game over |
| `dt` capped at 0.1 s | Frozen window doesn't teleport Pac-Man | No cap |
| `pygame.display.init()` + `pygame.font.init()`, never `pygame.init()` | `pygame.init()` starts audio → ALSA errors without a sound card | `pygame.init()` |
| **Config: broken file → message + all defaults** (game still starts) | Subject: clamp to safe defaults, log, continue | Print error and exit (rejected by the user) |
| Config: wrong type → default; out of range → clamped; missing key → silent default; unknown key → note | Subject V.3; predictable | — |
| Config: `true/false`, `NaN`, `3.0` rejected for integer fields; `NaN`/bools rejected for numbers | Python treats `True` as 1; JSON allows NaN | Accepting them |
| Config comments: full lines starting with `#` or `//` (after spaces), replaced by empty lines | Subject requires `#`; `//` optional; JSON errors keep correct line numbers | Inline comments |
| **Per-level maze sizes** (`levels` array) | Subject suggests it | One size for all levels |
| Fewer than 10 valid levels → last one repeated; none → 10 × 20×15 | Subject requires at least 10 levels | Error |
| Config's subject example key `pacgum` (a count) not used | A pacgum is placed in every open cell | Random subset of cells |
| Highscore file relative to the **config file's folder** | Same place whatever the launch folder; works when packaged | Relative to current folder |
| Highscore save: write `.tmp` then `os.replace` | An interrupted save can't destroy the scores | Writing in place |
| Highscore ties: older score stays above | First to reach a score keeps the place | Newer first |
| Missing highscore file → empty table **without** a message; corrupt → message | First launch is normal | Warning every first launch |
| Name entry always shown at game end; too-low score simply not added; empty name → `PLAYER`; Esc skips | Subject: "allow players to enter their name"; never blocks the player | Skipping the prompt for low scores |
| **Scenes set `self.next`; only `App.switch()` builds scenes** | One place for all transitions; no circular imports | Scenes creating each other |
| **Esc and P pause** the game (Esc no longer quits) | Pause menu required; Exit is in the main menu | Esc quits |
| Pause = the game is simply not updated; drawn darkened under the menu | Timer stops automatically | Separate pause flag in `Game` |
| Banners for 1.5 s on level complete / game over | Player sees what happened before the screen changes | Instant switch |
| Cell size from **desktop size** (`get_desktop_sizes`) | `display.Info()` returns the window size once a window exists | `display.Info()` (**replaced**) |
| Menus use a fixed `MENU_SIZE = (760, 560)`; the game window fits the maze | Window resized by the app when the scene's size differs | One fixed window |
| Kanban recommended (GitHub Projects) | PM evidence | **Not confirmed whether a board exists** |

---

## 6. Current state

### What works (verified by tests, scripted runs, and the user playing it)
- `make install`, `make lint`, `make lint-strict`, `make test` (**88 tests pass**), `make run`, `make clean`, `make fclean`.
- Main menu with highscores → Start Game → maze (level 1 seed from config, later random; per-level sizes; window resizes) → Pac-Man moves smoothly, eats dots (+10 / +50), HUD shows score/level/lives/time → P or Esc pauses (Resume / Main Menu) → level clear banner → next level … → victory or game over banner → end screen with name entry → score saved to the highscore file → back to the main menu showing it. Highscores and Instructions screens work.
- Bad configs never crash; Ctrl+C prints `Interrupted.`.

### Partially done / missing
- **No ghosts** (so no collisions, no frightened mode, `points_per_ghost` / `ghost_speed` / `frightened_time` / `ghost_respawn_delay` are read from the config but unused).
- **No cheat mode.**
- `make package` is a placeholder; no `pac-man.spec`.
- `README.md` doesn't exist yet (pyproject references it; `uv sync` still works because `package = false`).
- No `docs/project_management/` yet.
- `highscores.json` should be listed in `.gitignore` (recommended; not confirmed done).

### Locked versions (`uv.lock`)
pygame 2.6.1 · mazegenerator 2.1.0 · mypy 2.4.1 · flake8 7.4.1/7.5.0 (per Python version) · pytest 9.2.0 · pyinstaller 6.22.3 · pyinstaller-hooks-contrib 2026.10. `requires-python = ">=3.10"`. No `.python-version` pin.

### Project schema — current
```
pac-man/                         repo root
├── pac-man.py                   entry point (subject requires this exact name)
├── config.json                  commented config, 10 levels
├── Makefile                     install/run/debug/lint/lint-strict/test/package/clean/fclean
├── pyproject.toml               deps, uv source for the wheel, mypy + pytest config
├── uv.lock                      exact versions (committed)
├── .flake8                      flake8 config (flake8 can't read pyproject.toml)
├── .gitignore                   venv, caches, build/dist (+ should list highscores.json)
├── .gitattributes               * text=auto eol=lf
├── vendor/
│   └── mazegenerator-2.1.0-py3-none-any.whl   assigned package, unmodified
├── pacman/                      the game package
│   ├── __init__.py
│   ├── grid.py                  Grid, Direction, Grid.generate (ONLY importer of mazegenerator)
│   ├── action.py                Action enum + to_direction()
│   ├── player.py                Player + smooth movement
│   ├── game.py                  GameSettings, GameStatus, Game (rules; no pygame)
│   ├── config.py                load_config() → Config (validation, defaults)
│   ├── highscore.py             HighscoreTable, Entry, name rules, load/save
│   └── render/                  everything that imports pygame
│       ├── __init__.py          hides pygame banner
│       ├── app.py               window, main loop, App.switch() (scene changes)
│       ├── keys.py              key codes → Action (only place with key codes)
│       ├── text.py              Text: draws strings with pygame's default font
│       ├── tiles.py             builds images: rects, dots, Pac-Man
│       ├── maze_view.py         MazeView: maze background once, dots per frame
│       ├── game_view.py         GameView: cell size, Pac-Man sprites, draws a Game
│       └── scenes/              one module per group of screens
│           ├── __init__.py
│           ├── base.py          Scene, Next, AppContext, OptionList, colors, footer
│           ├── menus.py         MainMenuScene, HighscoresScene, InstructionsScene
│           ├── play.py          PlayScene (game + HUD + banners), PauseScene
│           └── end.py           EndScene (game over / victory + name entry)
└── tests/
    ├── test_game.py             16 tests
    ├── test_player.py           8 tests
    ├── test_config.py           33 tests (15 functions, some parametrized)
    └── test_highscore.py        31 tests (14 functions, some parametrized)
```

### Project schema — planned additions
```
pacman/
  ghost.py               Ghost, GhostMode (agreed interface, §7 item 1)
  ghost_ai.py            BFS chase / flee choices (pure functions on Grid) — optional split
  cheats.py              cheat toggles (or inside game.py if small)
  render/ghost_view.py   ghost images + drawing (or in tiles.py / game_view.py)
pac-man.spec             PyInstaller spec — MUST be at the repo root
docs/project_management/ timeline, Kanban exports, risks, team org, test plan, blockers
README.md                required sections (§7)
```
Rule of thumb: logic (no pygame) at `pacman/` top level; anything that draws or reads keys under `pacman/render/`. Only `grid.py` imports `mazegenerator`.

---

### File-by-file explanation

#### `pac-man.py`
- `len(sys.argv) != 2` → `Usage: python3 pac-man.py <config.json>` on stderr, exit 1.
- `config = load_config(sys.argv[1])` (never fails; prints warnings).
- `highscore_path(config_path, filename)`: absolute name kept; relative name resolved against the config file's folder.
- `rng = random.Random()` (own instance; immune to the package's global reseed).
- `make_grid(level)`: size `config.levels[level - 1]`; seed `config.seed` for level 1, else `rng.randint(1, 10**9)`; `Grid.generate(...)`.
- `new_game()`: `Game(config.settings, make_grid, rng)`.
- Builds `AppContext(config, HighscoreTable.load(path), path, new_game, Text())`, calls `run_app(ctx)`.
- Catches `MazeGenerationError` → `Error: …`, exit 1; `KeyboardInterrupt` → `Interrupted.`, exit 130.

#### `Makefile`
```make
PYTHON  := uv run python
MAIN    := pac-man.py
CONFIG  ?= config.json
MYPY_FLAGS := --warn-return-any --warn-unused-ignores \
              --ignore-missing-imports --disallow-untyped-defs \
              --check-untyped-defs
install:  checks `command -v uv` (prints install hint, exit 1 if missing), then `uv sync`
run:      $(PYTHON) $(MAIN) $(CONFIG)          # make run CONFIG=other.json works
debug:    $(PYTHON) -m pdb $(MAIN) $(CONFIG)
lint:     uv run flake8 . ; uv run mypy . $(MYPY_FLAGS)   # exact subject flags
lint-strict: uv run flake8 . ; uv run mypy . --strict
test:     uv run pytest
package:  @echo "TODO: PyInstaller build (uv run pyinstaller pac-man.spec)"
clean:    removes __pycache__ (skipping .venv), .mypy_cache .pytest_cache build dist
fclean:   clean + rm -rf .venv
```
`uv sync` creates `.venv`, installs runtime deps + the `dev` group, installs the wheel from `vendor/`, uses/writes `uv.lock`, removes anything not listed.

#### `pyproject.toml`
- `[project]` name `pac-man`, `requires-python = ">=3.10"`, deps `pygame>=2.5`, `mazegenerator`.
- `[dependency-groups] dev`: `flake8>=7.0`, `mypy>=1.10`, `pytest>=8.0`, `pyinstaller>=6.0`.
- `[tool.uv] package = false`; `[tool.uv.sources] mazegenerator = { path = "vendor/mazegenerator-2.1.0-py3-none-any.whl" }`.
- `[tool.mypy]` `python_version = "3.10"`, `exclude` `.venv/ venv/ build/ dist/ vendor/`; `ignore_missing_imports = true` for `mazegenerator` (no `py.typed`) so `--strict` works.
- `[tool.pytest.ini_options] testpaths = ["tests"]`, `pythonpath = ["."]`.

#### `.flake8`
Excludes `.git, .venv, venv, __pycache__, .mypy_cache, .pytest_cache, build, dist, vendor`. **Required**: without it `make lint` lints `.venv` and fails.

#### `config.json`
Every key commented with meaning, default and range. Values: `highscore_filename "highscores.json"`, `seed 42`, `lives 3`, `level_max_time 90`, `points_per_pacgum 10`, `points_per_super_pacgum 50`, `points_per_ghost 200`, `player_speed 6.0`, `ghost_speed 5.0`, `frightened_time 7.0`, `ghost_respawn_delay 5.0`, `levels` = 20×15, 21×15, 22×16, 23×16, 24×17, 25×17, 26×18, 27×18, 28×19, 29×19.

#### `pacman/grid.py`
- `Position = tuple[int, int]`, `CLOSED_CELL = 15`, `MIN_SIZE = 2`, `MazeGenerationError`.
- `Direction(Enum)`: values `(dx, dy, wall_bit)`: `UP=(0,-1,1)`, `RIGHT=(1,0,2)`, `DOWN=(0,1,4)`, `LEFT=(-1,0,8)`; properties `dx`, `dy`, `wall_bit`, `opposite` (table `_OPPOSITES`); `step(position)` → `(x+dx, y+dy)`. A wall exists if `cell & direction.wall_bit` is non-zero.
- `Grid(cells)` with `cells[y][x]`. `generate(width, height, seed)` (classmethod: size check, `redirect_stdout`, `MazeGenerator(size=…, perfect=False, seed=…)`, any exception → `MazeGenerationError`), `width`, `height`, `in_bounds`, `is_blocked` (15 or outside), `has_wall` (outside = walled), `can_move` (= `not has_wall`), `neighbors(x, y)` (cells reachable in one step — for ghost BFS), `open_cells()`, `corners()` → `[(0,0), (w-1,0), (w-1,h-1), (0,h-1)]`.

#### `pacman/action.py`
- `Action(Enum)` with `auto()` values: `UP, DOWN, LEFT, RIGHT, CONFIRM, BACK, PAUSE, DELETE`.
- `to_direction(action)`: the `Direction` for the 4 movement actions, `None` otherwise. `Action` is input (also used by menus); `Direction` is maze geometry.

#### `pacman/player.py`
- `@dataclass Player`: `position`, `direction: Direction | None = None`, `next_direction: Direction | None = None`, `progress: float = 0.0`.
- `advance(grid, dt, speed) -> list[Position]`:
  1. Reverse: if moving, `progress > 0` and `next_direction == direction.opposite` → `position = direction.step(position)`, `direction = next_direction`, `progress = 1 - progress`.
  2. `remaining = speed * dt`; loop: at a cell center (`progress == 0`) call `_choose_direction`; if `None` return; if `remaining < 1 - progress` add to progress and return; else arrive at the next cell, `progress = 0.0`, append it, continue.
- `_choose_direction(grid)`: buffered `next_direction` if open, else current `direction` if open, else `None`.
- `progress == 0` is safe because it is only ever *set* to `0.0`.

#### `pacman/game.py`
- `LevelProvider = Callable[[int], Grid]`; `GameStatus`: `PLAYING, LEVEL_WON, GAME_OVER, VICTORY`.
- `@dataclass(frozen=True) GameSettings`: `lives=3`, `level_count=10`, `level_max_time=90.0`, `player_speed=6.0`, `ghost_speed=5.0`, `frightened_time=7.0`, `ghost_respawn_delay=5.0`, `points_per_pacgum=10`, `points_per_super_pacgum=50`, `points_per_ghost=200`.
- `Game` (class-level annotations: `grid`, `start`, `time_left`, `player`, `pacgums`, `super_pacgums`): `__init__(settings, make_grid, rng)` → `score=0`, `lives`, `level=1`, `PLAYING`, `_start_level(1)`.
- `_start_level(level)`: grid, full timer, `start`, new `Player`, supers = corners, pacgums = open cells − supers − start.
- `next_level()`: only if `LEVEL_WON`; `level >= level_count` → `VICTORY`, else next level.
- `_lose_life()`: `lives -= 1`; ≤ 0 → `GAME_OVER`; else new `Player(start)`, timer reset; `# TODO: send the ghosts back to their corners.`
- `_find_player_start()`: center, else center-left, else `open_cells()[0]`.
- `update(dt, action)`:
  ```python
  if self.status != GameStatus.PLAYING:
      return
  self.time_left = max(0.0, self.time_left - dt)
  if self.time_left == 0:
      self._lose_life()
      return
  direction = to_direction(action)
  if direction is not None:
      self.player.next_direction = direction
  arrived = self.player.advance(self.grid, dt, self.settings.player_speed)
  for cell in arrived:
      if cell in self.pacgums:
          self.score += self.settings.points_per_pacgum
          self.pacgums.remove(cell)
      elif cell in self.super_pacgums:
          self.score += self.settings.points_per_super_pacgum
          self.super_pacgums.remove(cell)
          # TODO: make ghosts edible.
      if not (self.pacgums or self.super_pacgums):
          self.status = GameStatus.LEVEL_WON
          return
  # TODO (later): ghosts, collisions.
  ```
- `rng` is stored for future ghost randomness.

#### `pacman/config.py`
- Limits as tables at the top: `INT_KEYS` (`lives` 3 [1–9]; `points_per_pacgum` 10, `points_per_super_pacgum` 50, `points_per_ghost` 200 [0–100000]) and `FLOAT_KEYS` (`level_max_time` 90 [10–600]; `player_speed` 6, `ghost_speed` 5 [1–20]; `frightened_time` 7, `ghost_respawn_delay` 5 [1–60]); `MIN_LEVELS = 10`; width 14–50, height 10–40; defaults seed 42, `highscores.json`, 20×15. Changing a range = editing one line.
- `LevelSize(width, height)`, `Config(settings, levels, seed, highscore_filename)` (frozen dataclasses).
- `load_config(path)`: `_read_json` (file errors → `cannot read …`; invalid JSON → `not valid JSON (line L, column C: …)`; non-object → message; all fall back to `{}` = defaults) → notes for unknown keys → `_read_int` / `_read_float` / `_read_levels` / `_read_seed` / `_read_filename` → `GameSettings(level_count=len(levels), …)`.
- `strip_comments(text)`: lines starting (after spaces) with `#` or `//` become empty lines.
- `_is_number` rejects bools, NaN, infinity. Seed must be an int ≥ 1. Filename must be a non-empty string.
- `_read_levels`: not a list → 10 × default; non-object entry or non-int width/height → entry dropped; sizes clamped; none valid → defaults; fewer than 10 → last repeated.
- Messages: `Warning: config: …` / `Note: config: unknown key 'x' ignored.` on stderr. Example: `Warning: config: 'lives' must be between 1 and 9, got 25; using 9.`

#### `pacman/highscore.py`
- File format: `{"highscores": [{"name": "ALICE", "score": 1230}, ...]}`.
- `MAX_ENTRIES = 10`, `MAX_NAME_LENGTH = 10`, `DEFAULT_NAME = "PLAYER"`; `Entry(name, score)`.
- `is_valid_name(name)`: 1–10 chars, `[A-Za-z0-9 ]`, not only spaces. `clean_name(text)`: keeps allowed chars, trims, cuts to 10, `PLAYER` if empty.
- `HighscoreTable`: `entries` (copy, best first), `qualifies(score)` (table not full, or strictly better than the last), `add(name, score)` (cleans name, negative → 0, returns rank 1–10 or `None`), `load(path)` (classmethod; missing → empty silently; unreadable/invalid/unexpected → warning + empty; invalid entries skipped with a warning; >10 → best 10), `save(path)` (creates folder, writes `name.tmp`, `os.replace`; failure → warning, returns `False`).

#### `pacman/render/__init__.py`
Sets `PYGAME_HIDE_SUPPORT_PROMPT=1` before any pygame import (importing any `pacman.render.*` module runs this first).

#### `pacman/render/app.py`
- `FPS = 60`, `MAX_DT = 0.1`.
- `App(ctx)`: `scene` (starts as `MainMenuScene`), `play` (the game in progress, kept while paused), `running`.
- `switch(target)`: the only place building scenes: `QUIT` → stop; `MAIN_MENU` (drops the game); `HIGHSCORES`; `INSTRUCTIONS`; `NEW_GAME` → `PlayScene(ctx, ctx.new_game())`; `PAUSE` → `PauseScene(ctx, play)`; `RESUME` → back to `play`; `END` → `EndScene(ctx, score, won)`.
- `handle_events()`: window close → stop; KEYDOWN → `scene.handle_key(action_for_key(key), event.unicode)`.
- `frame(screen, dt)`: events → `scene.update(dt)` → if `scene.next` set, `switch` → resize window if `scene.window_size()` differs → `scene.draw` → `flip`; returns the (possibly new) screen.
- `run_app(ctx)`: `display.init()`, `font.init()`, window, caption "Pac-Man", loop `dt = min(clock.tick(FPS) / 1000, MAX_DT)`; `pygame.quit()` in `finally`.

#### `pacman/render/keys.py`
Arrows/WASD → UP/DOWN/LEFT/RIGHT; Enter → CONFIRM; Esc → BACK; P → PAUSE; Backspace → DELETE. `action_for_key(key)`.

#### `pacman/render/text.py`
`Text.draw(screen, text, size, color, position, anchor="center")` with anchors `center, topleft, topright, midleft, midright, midtop`; one `pygame.font.Font(None, size)` cached per size; returns the drawn box.

#### `pacman/render/tiles.py`
Colors `WALL_COLOR (200,200,210)`, `BLOCK_COLOR (60,90,200)`, `DOT_COLOR (255,255,255)`, `PACMAN_COLOR (255,220,0)`; `FACING_ANGLE` (RIGHT 0°, DOWN 90°, LEFT 180°, UP −90°). `make_rect` (off-screen filled image, used as a stamp), `make_dot_tile` (circle via `set_at`), `make_pacman_tile` (circle minus a mouth wedge, via `atan2`).

#### `pacman/render/maze_view.py` — `MazeView(grid, cell_size, top_offset)`
Wall thickness `max(1, cell//14)`; horizontal/vertical wall stamps (`cell + thickness` long to close corners); block stamp; dot tiles (radius `cell//12`, super `cell//5`). `pixel_size`; `to_pixels(x, y)` accepts floats; `_build_background()` once per level (blocks + wall lines); `draw(screen, pacgums, super_pacgums)` every frame.

#### `pacman/render/game_view.py`
- `HUD_HEIGHT = 40`, `MAX_CELL_SIZE = 40`, `MIN_CELL_SIZE = 12`, `MOUTH_FRAMES = (70, 35, 5, 35)`.
- `pick_cell_size(grid)`: 90 % of the **desktop** size (`get_desktop_sizes()[0]`) minus HUD → largest fitting cell size, clamped 12–40.
- `PacmanSprites(cell_size)`: 16 images (4 directions × 4 mouth frames), radius `max(3, int(cell*0.4))`; `get(facing, progress, moving)`.
- `GameView(game)`: `maze`, `sprites`, `facing`; `window_size`; `follow()` (new level → new `MazeView`, sprites rebuilt if cell size changed, facing reset; keeps facing when stopped); `draw(screen)` (maze, dots, Pac-Man at `position + direction × progress`).

#### `pacman/render/scenes/base.py`
`MENU_SIZE = (760, 560)`; colors `BLACK, WHITE, GREY, YELLOW, RED`; `Next`; `AppContext` (dataclass); `Scene` base (`window_size` → `MENU_SIZE`, `handle_key(action, char)`, `update(dt)`, `draw` abstract); `OptionList(options)` (`handle(action)` → Up/Down wrap around, Enter returns the chosen index; `draw` with the selected option yellow between `> <`); `draw_footer(screen, text, hint)`.

#### `pacman/render/scenes/menus.py`
`MAIN_OPTIONS` = Start Game → `NEW_GAME`, Highscores → `HIGHSCORES`, Instructions → `INSTRUCTIONS`, Exit → `QUIT`. `draw_highscores(...)` (rank+name left-aligned, score right-aligned, "No scores yet" if empty). `MainMenuScene` (title, options at left, top 10 at right; Esc does nothing here), `HighscoresScene` and `InstructionsScene` (Enter/Esc → main menu; instructions take their numbers from the config).

#### `pacman/render/scenes/play.py`
- `BANNER_TIME = 1.5`.
- `PlayScene(ctx, game)`: `view = GameView(game)`, `pending` action, banner state. `window_size` = game view's. `handle_key`: P/Esc → `Next.PAUSE`; other actions stored for the next update. `update(dt)`: while a banner is shown, count down then call its follow-up; otherwise `game.update(dt, pending)`; `LEVEL_WON` → banner "LEVEL n COMPLETE!" then `next_level()` (→ `END` if `VICTORY`); `GAME_OVER` → banner "GAME OVER" then `END`; `view.follow()` every frame. `draw`: game, HUD (`SCORE n` left, `LEVEL a/b` center, `LIVES n   TIME t` right, time rounded up with `math.ceil`), banner.
- `PauseScene(ctx, play)`: same window size; P/Esc → `RESUME`; options Resume / Main Menu; draws the game, a semi-transparent black layer (alpha 170), "PAUSED" and the options.

#### `pacman/render/scenes/end.py`
`accepts(char)` (ASCII letter/digit/space). `EndScene(ctx, score, won)`: title "YOU WIN!" + congratulations, or "GAME OVER"; final score; "New highscore!" or "Not enough for the top 10 this time."; name field with blinking cursor (`BLINK_PERIOD = 1.0`). Keys: typed characters (W/A/S/D are letters here), Backspace (`DELETE`), Enter → `highscores.add` + `save` → main menu, Esc → main menu without saving.

#### Tests
- `test_game.py` (16): start state, placement, start left of a blocked center, eating, super-pacgum, level win, no update after win, next level keeps score/lives, victory after last level, next_level only when won, timer (counts down, frozen when not playing, timeout costs a life and keeps dots, last life → game over, reset on next level), buffered input.
- `test_player.py` (8): standing still, part of a cell, arriving, stopping at a wall, reverse mid-step, no start into a wall, buffered turn, `opposite`.
- `test_config.py` (33 cases): project `config.json` loads with no warnings, full valid file, comments, line numbers kept, empty object, broken files, missing file, unknown key, `lives`/`level_max_time`/`seed`/filename validation, levels not a list, clamping/dropping/padding, no valid level.
- `test_highscore.py` (31 cases): name validity, `clean_name`, ordering, top 10, too-low score, ties, input cleaning, save/load round trip, missing file silent, broken files, invalid entries, >10 entries, save failure, folder creation.

---

## 7. Pending work / next steps

Prioritized. Items 1–6 are for the teammate (ghosts and cheats); 7+ to be divided.

- [ ] **1. `Ghost` class (`pacman/ghost.py`)** — agreed interface (may be adjusted if needed):
  ```python
  class GhostMode(Enum):
      CHASE = auto()        # normal: hunts Pac-Man
      FRIGHTENED = auto()   # after a super-pacgum: flees, can be eaten
      EATEN = auto()        # waiting in its corner to respawn (not drawn)

  @dataclass
  class Ghost:
      home: Position                  # its corner, where it spawns and respawns
      position: Position
      direction: Direction | None = None
      progress: float = 0.0           # same meaning as Player.progress
      mode: GhostMode = GhostMode.CHASE
      respawn_timer: float = 0.0      # seconds left before an EATEN ghost returns
  ```
  - `game.ghosts: list[Ghost]`: 4 ghosts created in `_start_level`, one per corner in the order of `grid.corners()`.
  - `game.frightened_time_left: float`: 0 when not frightened (renderer can flash ghosts near the end).
  - Movement like `Player.advance` (cell + progress) at `settings.ghost_speed`; first version: random open direction at each cell center using `game.rng`, no U-turn unless dead end.
- [ ] **2. Chase**: at each cell center take the neighbor that shortens the BFS distance to Pac-Man (`grid.neighbors()`); all ghosts may share the logic.
- [ ] **3. Collisions + lives**: collide when drawn positions (`position + direction × progress`) are < 0.5 cell apart. `CHASE` → `_lose_life()` and implement its TODO (all ghosts back home). Beware characters swapping cells within one update.
- [ ] **4. Frightened mode** (the TODO in `update`): for `settings.frightened_time` seconds ghosts flee (neighbor maximizing distance); another super-pacgum resets the timer.
- [ ] **5. Eaten ghosts**: +`points_per_ghost`, ghost → `EATEN`, back in its corner after `settings.ghost_respawn_delay` seconds.
- [ ] **6. Draw ghosts**: pixel-drawn sprites (no `pygame.draw`), colored by mode, skip `EATEN`; drawn in `GameView.draw` (or a separate `render/ghost_view.py` called from it).
- [ ] **7. Cheat mode**: new `Action`s + keys in `render/keys.py`; invincibility, level skip (set `LEVEL_WON`), ghost freeze, extra lives, speed boost; show the keys on the Instructions screen (`menus.py`) and in the README; maybe a HUD indicator.
- [ ] **8. Packaging**: `pac-man.spec` at the repo root (entry `pac-man.py`, include `config.json` and an instructions text file, windowed app, check pygame's default font is bundled); `make package` → `uv run pyinstaller --noconfirm pac-man.spec`; resolve bundled file paths via `sys._MEIPASS` when frozen (config default path, highscore location must be writable); zip `dist/…`; upload to itch.io as a private/unlisted build (manually or with `butler`). **Never tried — highest-risk item.**
- [ ] **9. Project-management docs** in `docs/project_management/`: plan/timeline vs actual, Kanban exports, risk analysis, decisions log (§5 can seed it), team organization (who did what, how decisions were made), acceptance test plan (features tested, bugs found/fixed), blockers.
- [ ] **10. README.md** — see checklist below.
- [ ] **11. Small cleanups**: add `highscores.json` to `.gitignore`; optionally pin a Python version (`uv python pin 3.12` → `.python-version`) — a suggestion, not decided.
- [ ] **12. Defense prep**: both members walk through every file; practice small recodes (e.g. change a color, points, a config range, the start fallback, a menu option).

### README checklist (things to remember to write)
- **Line 1, italic, exact:** `*This project has been created as part of the 42 curriculum by <login1>, <login2>.*` (logins unknown).
- **Description**, **Instructions** (`make install`, `make run`, `make run CONFIG=…`, `make debug`, `make lint`, `make test`, `make package`; uv required: `curl -LsSf https://astral.sh/uv/install.sh | sh`; controls: arrows/WASD move, P or Esc pause, Enter select, Backspace in name entry, cheat keys).
- **Resources** + **how AI was used** (which tasks and which parts — be honest and specific).
- **Configuration**: every key, type, default, valid range; clamping/default behavior; `#` and `//` full-line comments; unknown keys ignored; broken file → defaults with a message; at least 10 levels (last one repeated if fewer); minimum maze 14×10 (below that the package omits the 42); the subject's `pacgum` count key is not used (a pacgum in every open cell).
- **Highscore**: JSON format and location (next to the config file), top 10, name rules (`clean_name`, `PLAYER` default), ties, robustness (missing/corrupt file, invalid entries), safe save (temporary file + replace), why this design.
- **Maze Generation**: `mazegenerator` 2.1.0 from `vendor/`, used as-is via `Grid.generate` (`size=(w,h)`, `perfect=False`, config seed for level 1, random after); only `grid.py` imports it; wall-bit encoding; **quirks we adapted to** (wrong README kwargs, global `random` reseed, crashes on bad sizes, stdout warnings, center inside the 42 on even widths → start one cell left, 2 unavoidable dead ends in the 42 pockets).
- **Implementation**: thin-wall cell grid; smooth movement (cell + progress, buffered turns, instant reverse, multi-cell arrival list); headless `Game` driven by `update(dt, action)`; time only from `dt`, randomness only from the injected `rng`; `dt` cap; scenes; pixel-drawn sprites and the pygame ↔ MLX table.
- **General Software Architecture**: modules/classes and relationships (schema above), logic vs render split, Action/Direction separation, scenes + `App.switch()`.
- **Project Management**: overview + link to `docs/project_management/`.
- **Design choices the subject leaves open**: level won when all pacgums **and** super-pacgums are eaten (matches the original); timer expiry costs a life (back to start, timer reset, dots stay); ghost chase behavior; name entry always offered, too-low scores not added.
- Feature list, cheat mode, itch.io link and in-package instructions.

---

## 8. Open questions and risks

- **Logins** of both members — needed for README line 1.
- **Packaging never tested** (PyInstaller + pygame + bundled config/font + writable highscore location + itch.io upload). Highest technical risk.
- **Campus acceptance of pygame** under the MLX rule — suggested checking with peers already evaluated on this project; not confirmed. Using several font sizes goes beyond what `mlx_string_put` offers, though the equivalent function exists.
- **Who does packaging, README and PM docs** — to be discussed between the two members.
- **Other machines**: tested on the user's machine; worth running `make install && make run` on the teammate's machine and a school machine.
- **Reference screenshot origin** — early on, the user shared a screenshot (thin walls, one dot per cell, blue "42", ghosts in corners, a HUD) as the target look. Where it came from is not known; nothing from it is in the repo.
- **Collision detection between frames** (Pac-Man and a ghost swapping cells in one update) — to handle with ghosts.
- **Python version differences** between machines (no pin).
- **The defense will edit the config and may ask for a recode** — both members must understand all code.

---

## 9. Gotchas and lessons learned

- `mazegenerator` README examples are wrong; use `size=(w, h)`. `.maze` is a property.
- The package **reseeds global `random`** — always use the injected `rng`.
- For even widths the center is a "42" block; the cell to the **left** is always open (right is not).
- **flake8 does not read `pyproject.toml`** — `.flake8` is mandatory.
- pytest needs `pythonpath = ["."]` to import `pacman` (because `package = false`).
- `pygame.init()` starts audio → ALSA errors without a sound card; use `pygame.display.init()` and `pygame.font.init()`.
- Set `PYGAME_HIDE_SUPPORT_PROMPT` before importing pygame (done in `pacman/render/__init__.py`).
- **`pygame.display.Info().current_w/h` returns the window size once a window exists**, not the screen size → use `pygame.display.get_desktop_sizes()[0]` (fixed in `game_view.py`).
- Avoid `pygame.draw.*`, `transform.rotate/scale`, `mixer`, sprite groups (MLX rule). Draw shapes with `set_at`; pre-build rotated variants.
- In the name entry, W/A/S/D arrive both as movement actions and as typed characters: the end scene uses only the characters (and Enter/Esc/Backspace actions).
- Indexing: cells are `cells[y][x]`, methods take `(x, y)`; test with **non-square** mazes.
- Float tests: `pytest.approx`. Exact compares `progress == 0` and `time_left == 0` are safe because those values are *assigned* exactly 0.0.
- In Python `True == 1`, so config validation must reject bools explicitly; JSON also accepts `NaN`.
- Ctrl+C raises `KeyboardInterrupt` with a traceback unless caught (caught in `pac-man.py`).
- When testing by killing the program with `timeout`, run `.venv/bin/python` directly: `uv run` may drop part of the output when killed.
- Real-clock headless runs are not deterministic; use a fixed `dt` / fake clock for before/after comparisons.
- A fresh `MainMenuScene` starts with "Start Game" selected (matters for scripted key tests).
- PyInstaller bundles: relative paths break inside the bundle; use `sys._MEIPASS` when frozen.
- Dead ends tried and reversed: the `(2w+1)×(2h+1)` tile grid + `maze_adapter.py`; package output validation; a `GridLike` Protocol in the renderer; `render/preview.py`; `display.Info()` for the cell size.

---

## 10. Resources and references

### Files
- Subject: `pacman_subject.md` (v1.5) in the claude.ai Project **"PacMan"**; this handover is saved there as `claude/HANDOVER.md`.
- Repo files: see §6 schema. Wheel: `vendor/mazegenerator-2.1.0-py3-none-any.whl`.

### Commands
```bash
make install            # needs uv; runs `uv sync`
make run                # uv run python pac-man.py config.json
make run CONFIG=x.json
make debug              # pdb
make lint               # flake8 . + mypy . (subject flags)
make lint-strict        # flake8 . + mypy . --strict
make test               # pytest (88 tests)
make clean / make fclean
SDL_VIDEODRIVER=dummy … # run pygame without a window for scripted tests
```
Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`

### Links mentioned
- uv installer: https://astral.sh/uv/install.sh
- Arcade (considered, rejected): https://pypi.org/project/arcade/ , docs https://api.arcade.academy
- itch.io (target platform) and its `butler` upload tool — no project page exists yet.
- GitHub Projects suggested for Kanban — not confirmed created.

### Credentials
None used so far. An itch.io account will be needed for the upload (location not discussed).

### People
- The user (login unknown).
- The teammate (login unknown).
- Authors of `mazegenerator` (another group; no contact given).
