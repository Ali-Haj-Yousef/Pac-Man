# Acceptance test plan

"Auto" = `make test`. "Script" = scripted run without a window.
Tick "Hand" after checking on a real screen.

| Feature | Auto | Script | Hand |
|---|---|---|---|
| One `.json` argument, no traceback | yes | | [ ] |
| Bad or hostile config | yes | | [ ] |
| Highscores load, save, errors | yes | yes | [ ] |
| Movement, walls, buffered turn | yes | yes | [ ] |
| Dots, score, level win | yes | yes | [ ] |
| Ghost chase, flee, never through walls | yes | yes | [ ] |
| Collision, lives, game over | yes | yes | [ ] |
| Frightened, eaten, respawn | yes | partly | [ ] |
| Every cheat | yes | partly | [ ] |
| 10 levels then victory, name entry | partly | yes | [ ] |
| Pause, resume, back to menu | | yes | [ ] |
| Maze failure shows a screen | | yes | [ ] |
| Packaged game starts | | yes (Linux) | [ ] |
| Install from itch.io | | | [ ] |

## Bugs found and fixed

| Bug | Fix |
|---|---|
| Start cell blocked on even widths | start one cell left |
| Wrong cell size after the window opened | use the desktop size |
| Very deep JSON, huge numbers: traceback | catch and use defaults |
| Highscore name `/` or with a null byte: traceback | catch and warn |
| No display: traceback | last-resort message |
| Pause hint drawn over the cheat bar | moved under the menu |
