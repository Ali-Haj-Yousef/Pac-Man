# Walkthrough of the algorithms

Read the idea first, then open the named function.

## 1. One frame of the game (`Game.update`)

```
timer - dt -> reached 0? -> lose a life
      |
cut dt into small steps; for each:
  frightened timer -> move Pac-Man -> eat -> move ghosts -> collisions
```

**Why steps?** Before: with one big move, Pac-Man at cell 3 going right
and a ghost at cell 4 going left can swap places, and no check ever sees
them close. After: nobody moves more than 0.25 cell between two checks,
so the distance cannot jump over the 0.5 touching zone.

## 2. Distances (`ghost_ai.distances_from`)

Breadth-first search: start at the target with distance 0, give its
open neighbours 1, their unvisited neighbours 2, and so on.

```
T  1  2  3        a ghost standing on "3" looks at its neighbours
1  2 |3  4        and steps to the smallest number (chase) or the
2  3 |4  5        largest one (flee)
```

A straight-line distance would ignore walls and trap ghosts behind them.

## 3. Chasing (`ghost_ai._chase`)

All four use the same search; only the **target** changes:
Pac-Man (red), 4 cells ahead (pink), Pac-Man or a random way (cyan),
Pac-Man or home (orange). Before: four identical ghosts walk on top of
each other. After: they arrive from different sides.

## 4. Fleeing (`ghost_ai.flee`)

Take the open way that ends farthest from Pac-Man, but do not turn back.
Before this rule, a ghost in the farthest corner stepped out and in
forever. Turning back is allowed when every other way ends fewer than 3
steps from him.

## 5. Ghost life cycle (`ghost.py`)

```
start (all together) -> CHASE -> (super-pacgum) -> FRIGHTENED -> (time over) -> CHASE
                                          |
                                    (touched) -> EATEN -> (delay)
                                                 -> CHASE, at home
```

## 6. Cheats (`Game.apply_cheat`)

Keys become actions (`render/keys.py`), `PlayScene.handle_key` passes
cheat actions to the game, which ignores them unless cheat mode is on.

## Practice recodes

| Request | Where |
|---|---|
| ghosts faster when few dots remain | `Game._move_ghosts` |
| 200, 400, 800... for ghosts eaten in a row | `Game._check_collisions`, reset in `_frighten_ghosts` |
| change a ghost colour | `GHOST_COLORS` in `render/ghost_view.py` |
| add a cheat | `Action`, `keys.py`, `Game.apply_cheat` |
| bonus time on level clear | `Game.next_level` |
