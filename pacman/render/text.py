"""Draw text on the screen (pygame.font + blit, like mlx_string_put)."""

from typing import Literal

import pygame

Color = tuple[int, int, int]
Anchor = Literal["center", "topleft", "topright", "midleft",
                 "midright", "midtop"]


class Text:
    """Draws strings with pygame's default font, one Font per size."""

    def __init__(self) -> None:
        """Create an empty font cache (fonts are loaded on first use)."""
        self._fonts: dict[int, pygame.font.Font] = {}

    def _font(self, size: int) -> pygame.font.Font:
        """Return the default font at this size, loading it once."""
        if size not in self._fonts:
            self._fonts[size] = pygame.font.Font(None, size)
        return self._fonts[size]

    def draw(self, screen: pygame.Surface, text: str, size: int,
             color: Color, position: tuple[int, int],
             anchor: Anchor = "center") -> pygame.Rect:
        """Draw text with the given point of its box at position.

        Args:
            screen: Where to draw.
            text: The string to draw.
            size: Font size in pixels.
            color: Text color.
            position: Pixel position of the anchor point.
            anchor: Which point of the text box is placed at position.

        Returns:
            The box the text was drawn in.
        """
        image = self._font(size).render(text, True, color)
        box = image.get_rect()
        setattr(box, anchor, position)
        screen.blit(image, box)
        return box
