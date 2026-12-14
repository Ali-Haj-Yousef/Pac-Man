"""Ghost decisions: pure functions that pick a direction at a cell center.

Distances are real walking distances in the maze, found with a
breadth-first search (BFS), not straight lines through the walls.
"""
import random
from collections import deque

from pacman.ghost import Ghost, GhostMode, Personality
from pacman.grid import Direction, Grid, Position
from pacman.player import Player

# The AMBUSHER aims this many cells ahead of Pac-Man.
AMBUSH_CELLS = 4
# The SHY ghost goes home when it is this close to Pac-Man (in steps).
SHY_DISTANCE = 8
# A fleeing ghost may turn back only if every other way ends this close.
DANGER_DISTANCE = 3
# Chance that the WANDERER chases at a given cell.
WANDERER_CHASE_CHANCE = 0.5


def distances_from(grid: Grid, source: Position) -> dict[Position, int]:
    """Number of steps from source to every cell that can be reached.

    Args:
        grid: The maze.
        source: The cell to measure from.

    Returns:
        A mapping from cell to walking distance (source maps to 0).
    """
    distances = {source: 0}
    queue = deque([source])
    while queue:
        cell = queue.popleft()
        for neighbor in grid.neighbors(*cell):
            if neighbor not in distances:
                distances[neighbor] = distances[cell] + 1
                queue.append(neighbor)
    return distances


def open_directions(grid: Grid, cell: Position) -> list[Direction]:
    """The directions without a wall from this cell."""
    return [d for d in Direction if grid.can_move(cell[0], cell[1], d)]


def toward(grid: Grid, cell: Position,
           target: Position) -> Direction | None:
    """First step of a shortest path from cell to target.

    Returns:
        The direction, or None if already there or unreachable.
    """
    if cell == target:
        return None
    distances = distances_from(grid, target)
    options = [d for d in open_directions(grid, cell)
               if d.step(cell) in distances]
    if not options:
        return None
    return min(options, key=lambda d: distances[d.step(cell)])


def wander(grid: Grid, cell: Position, current: Direction | None,
           rng: random.Random) -> Direction | None:
    """A random open way, without turning back unless it is the only one."""
    options = open_directions(grid, cell)
    if not options:
        return None
    forward = [d for d in options
               if current is None or d != current.opposite]
    return rng.choice(forward or options)


def flee(grid: Grid, cell: Position, current: Direction | None,
         threat: Position, rng: random.Random) -> Direction | None:
    """The way that ends farthest from the threat.

    Turning back is only considered when every other way leads close to
    the threat; otherwise a cornered ghost would shake back and forth.
    """
    options = open_directions(grid, cell)
    if not options:
        return None
    distances = distances_from(grid, threat)

    def distance(direction: Direction) -> int:
        """Walking distance from the threat after one step."""
        return distances.get(direction.step(cell), 0)

    forward = [d for d in options
               if current is None or d != current.opposite]
    if not forward or all(distance(d) < DANGER_DISTANCE for d in forward):
        forward = options
    best = max(distance(d) for d in forward)
    return rng.choice([d for d in forward if distance(d) == best])


def player_cell(player: Player) -> Position:
    """The cell Pac-Man is closest to."""
    if player.direction is not None and player.progress >= 0.5:
        return player.direction.step(player.position)
    return player.position


def ambush_target(grid: Grid, player: Player) -> Position:
    """The cell up to AMBUSH_CELLS ahead of Pac-Man, stopping at a wall."""
    cell = player_cell(player)
    if player.direction is None:
        return cell
    for _ in range(AMBUSH_CELLS):
        if not grid.can_move(cell[0], cell[1], player.direction):
            break
        cell = player.direction.step(cell)
    return cell


def _chase(ghost: Ghost, grid: Grid, player: Player,
           rng: random.Random) -> Direction | None:
    """The direction this ghost's personality wants while chasing."""
    cell = ghost.position
    target = player_cell(player)
    if ghost.personality == Personality.AMBUSHER:
        ahead = ambush_target(grid, player)
        if ahead != cell:
            target = ahead
    elif ghost.personality == Personality.WANDERER:
        if rng.random() >= WANDERER_CHASE_CHANCE:
            return wander(grid, cell, ghost.direction, rng)
    elif ghost.personality == Personality.SHY:
        if distances_from(grid, target).get(cell, 0) <= SHY_DISTANCE:
            target = ghost.home
    return toward(grid, cell, target)


def choose_direction(ghost: Ghost, grid: Grid, player: Player,
                     rng: random.Random) -> Direction | None:
    """Where a ghost goes from the center of its cell.

    Args:
        ghost: The ghost deciding.
        grid: The maze.
        player: Pac-Man.
        rng: The game's random generator.

    Returns:
        An open direction, or None if the cell has no way out.
    """
    if ghost.mode == GhostMode.FRIGHTENED:
        return flee(grid, ghost.position, ghost.direction,
                    player_cell(player), rng)
    direction = _chase(ghost, grid, player, rng)
    if direction is None:  # already on the target
        return wander(grid, ghost.position, ghost.direction, rng)
    return direction
