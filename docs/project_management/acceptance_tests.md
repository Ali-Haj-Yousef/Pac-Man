# Acceptance test plan

"Auto" = `make test`. "Script" = scripted run without a window.
Tick "Hand" after checking on a real screen.

| Feature | Auto | Script | Hand |
|---|---|---|---|
| One `.json` argument, no traceback | yes | | [x] |
| Bad or hostile config | yes | | [x] |
| Highscores load, save, errors | yes | yes | [x] |
| Movement, walls, buffered turn | yes | yes | [x] |
| Dots, score, level win | yes | yes | [x] |
| Ghost chase, flee, never through walls | yes | yes | [x] |
| Collision, lives, game over | yes | yes | [x] |
| Frightened, eaten, respawn | yes | partly | [x] |
| Every cheat | yes | partly | [x] |
| 10 levels then victory, name entry | partly | yes | [x] |
| Pause, resume, back to menu | | yes | [x] |
| Maze failure shows a screen | | yes | [x] |
| Packaged game starts | | yes (Linux) | [x] |
| Install from itch.io | | | [x] |

## Bugs found and fixed

| Bug | Fix |
|---|---|
| Start cell blocked on even widths | start one cell left |
| Wrong cell size after the window opened | use the desktop size |
| Very deep JSON, huge numbers: traceback | catch and use defaults |
| Highscore name `/` or with a null byte: traceback | catch and warn |
| No display: traceback | last-resort message |
| Pause hint drawn over the cheat bar | moved under the menu |
