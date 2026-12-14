"""Rendering package: the only place in the project that imports pygame."""
import os

# Must be set before pygame is imported anywhere.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
