"""Build the small images used to draw the maze and the characters."""

import math
import pygame

from pacman.grid import Direction

Color = tuple[int, int, int]

WALL_COLOR: Color = (200, 200, 210)
BLOCK_COLOR: Color = (60, 90, 200)
DOT_COLOR: Color = (255, 255, 255)
PACMAN_COLOR: Color = (255, 220, 0)

# Angle each direction faces on screen, in degrees (y grows downward).
FACING_ANGLE = {
    Direction.RIGHT: 0.0,
    Direction.DOWN: 90.0,
    Direction.LEFT: 180.0,
    Direction.UP: -90.0,
}


def make_rect(width: int, height: int, color: Color) -> pygame.Surface:
    """Create a solid rectangle image.

    Used for wall lines (thin rectangles) and solid blocks.

    Args:
        width: Width in pixels.
        height: Height in pixels.
        color: Fill color.

    Returns:
        A width x height surface filled with color.
    """
    rect = pygame.Surface((width, height))
    rect.fill(color)
    return rect


def make_dot_tile(size: int, radius: int) -> pygame.Surface:
    """Create a tile with a filled circle in its center.

    The circle is drawn pixel by pixel with set_at (no pygame.draw),
    and everything outside it stays transparent.

    Args:
        size: Width and height of the tile in pixels.
        radius: Radius of the dot in pixels.

    Returns:
        A transparent size x size surface with a dot in the middle.
    """
    tile = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            dx = x - center
            dy = y - center
            if dx * dx + dy * dy <= radius * radius:
                tile.set_at((x, y), DOT_COLOR)
    return tile


def make_pacman_tile(size: int, radius: int, facing: Direction,
                     mouth_degrees: float) -> pygame.Surface:
    """Create a Pac-Man image: a disc with a wedge-shaped mouth.

    Drawn pixel by pixel with set_at (no pygame.draw, no rotation):
    a pixel is part of Pac-Man if it is inside the circle and not inside
    the mouth wedge pointing in the facing direction.

    Args:
        size: Width and height of the tile in pixels.
        radius: Radius of Pac-Man in pixels.
        facing: Direction the mouth points to.
        mouth_degrees: Opening of the mouth (0 = closed).

    Returns:
        A transparent size x size surface with Pac-Man in the middle.
    """
    tile = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size - 1) / 2
    facing_angle = FACING_ANGLE[facing]
    for y in range(size):
        for x in range(size):
            dx = x - center
            dy = y - center
            if dx * dx + dy * dy > radius * radius:
                continue
            angle = math.degrees(math.atan2(dy, dx))
            # Difference with the facing angle, kept between -180 and 180.
            diff = (angle - facing_angle + 180) % 360 - 180
            if abs(diff) < mouth_degrees / 2:
                continue
            tile.set_at((x, y), PACMAN_COLOR)
    return tile


def _in_ghost_body(dx: float, dy: float, radius: int) -> bool:
    """True if the offset from the center is inside the ghost's shape.

    A round head, straight sides and a bottom edge with three points.
    """
    if abs(dx) > radius or dy < -radius or dy > radius:
        return False
    if dy <= 0:
        return dx * dx + dy * dy <= radius * radius
    # Position inside one of the 3 "feet", from 0 to 1.
    phase = ((dx + radius) / (2 * radius) * 3) % 1
    notch = (1 - abs(2 * phase - 1)) * radius * 0.35
    return dy <= radius - notch


def _eye_color(dx: float, dy: float, radius: int,
               look: Direction | None) -> Color | None:
    """The color of an eye pixel, or None if this pixel is not an eye.

    Without a look direction (frightened) the eyes are two small dots.
    """
    for side in (-1, 1):
        ex = dx - side * radius * 0.38
        ey = dy + radius * 0.2
        if look is None:
            if ex * ex + ey * ey <= (radius * 0.16) ** 2:
                return (255, 200, 170)
            continue
        px = ex - look.dx * radius * 0.13
        py = ey - look.dy * radius * 0.13
        if px * px + py * py <= (radius * 0.16) ** 2:
            return (20, 30, 120)
        if ex * ex + ey * ey <= (radius * 0.3) ** 2:
            return (255, 255, 255)
    return None


def make_ghost_tile(size: int, radius: int, color: Color | None,
                    look: Direction | None) -> pygame.Surface:
    """Create a ghost image, pixel by pixel with set_at.

    Args:
        size: Width and height of the tile in pixels.
        radius: Half the width of the ghost in pixels.
        color: Body color, or None to draw only the eyes.
        look: Direction the pupils point to, or None for frightened eyes.

    Returns:
        A transparent size x size surface with the ghost in the middle.
    """
    tile = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            dx = x - center
            dy = y - center
            eye = _eye_color(dx, dy, radius, look)
            if eye is not None:
                tile.set_at((x, y), eye)
            elif color is not None and _in_ghost_body(dx, dy, radius):
                tile.set_at((x, y), color)
    return tile
