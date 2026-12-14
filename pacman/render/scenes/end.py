"""Game over / victory screen with the name entry for the highscores."""
import pygame

from pacman.action import Action
from pacman.highscore import MAX_NAME_LENGTH
from pacman.render.scenes.base import (BLACK, GREY, RED, WHITE, YELLOW,
                                       AppContext, Next, Scene, draw_footer)

# The text cursor blinks once per second.
BLINK_PERIOD = 1.0


def accepts(char: str) -> bool:
    """True for characters allowed in a name: ASCII letters, digits, space."""
    return (len(char) == 1 and char.isascii()
            and (char.isalnum() or char == " "))


class EndScene(Scene):
    """Final score, then the player types a name to save it."""

    def __init__(self, ctx: AppContext, score: int, won: bool) -> None:
        """Show the end of a game.

        Args:
            ctx: The shared context.
            score: The final score.
            won: True after the last level, False after losing all lives.
        """
        super().__init__(ctx)
        self.score = score
        self.won = won
        self.name = ""
        self.clock = 0.0
        self.new_highscore = ctx.highscores.qualifies(score)

    def handle_key(self, action: Action | None, char: str) -> None:
        """Type the name; Backspace deletes; Enter saves; Esc skips."""
        if action == Action.CONFIRM:
            self._save()
            self.next = Next.MAIN_MENU
        elif action == Action.BACK:
            self.next = Next.MAIN_MENU
        elif action == Action.DELETE:
            self.name = self.name[:-1]
        elif accepts(char) and len(self.name) < MAX_NAME_LENGTH:
            # Letters like W/A/S/D are typed here, not used as moves.
            self.name += char

    def _save(self) -> None:
        """Add the score to the table and write the file.

        add() cleans the name (an empty one becomes 'PLAYER') and simply
        drops a score that is too low for the top 10.
        """
        self.ctx.highscores.add(self.name, self.score)
        self.ctx.highscores.save(self.ctx.highscore_path)

    def update(self, dt: float) -> None:
        """Advance the cursor blink."""
        self.clock = (self.clock + dt) % BLINK_PERIOD

    def draw(self, screen: pygame.Surface) -> None:
        """Title, final score, and the name field."""
        text = self.ctx.text
        screen.fill(BLACK)
        if self.won:
            text.draw(screen, "YOU WIN!", 90, YELLOW, (380, 90))
            text.draw(screen, "Congratulations, you cleared every level!",
                      32, WHITE, (380, 160))
        else:
            text.draw(screen, "GAME OVER", 90, RED, (380, 110))
        text.draw(screen, f"Final score: {self.score}", 44, WHITE,
                  (380, 230))
        if self.new_highscore:
            text.draw(screen, "New highscore!", 34, YELLOW, (380, 280))
        else:
            text.draw(screen, "Not enough for the top 10 this time.", 28,
                      GREY, (380, 280))
        text.draw(screen, "Enter your name:", 34, WHITE, (380, 345))
        cursor = "_" if self.clock < BLINK_PERIOD / 2 else " "
        text.draw(screen, self.name + cursor, 48, YELLOW, (380, 400))
        text.draw(screen, f"(up to {MAX_NAME_LENGTH} letters, digits or "
                  "spaces)", 24, GREY, (380, 445))
        draw_footer(screen, text, "Enter to save, Esc to skip")
