# Risks and blocking points

| Risk | Impact | Mitigation | State |
|---|---|---|---|
| Maze package behaves unlike its README | no maze | read its source, probe many sizes | handled |
| Reviewer edits the config with bad values | crash | validate everything, hostile-input tests | handled |
| Packaged game differs from the sources | demo fails | `paths.py`, smoke test of the build | Linux checked |
| Build made on a newer Linux than the reviewer's | demo fails | build on a school machine | open |
| pygame judged not MLX-like (fonts, sizes) | rejected | list of equivalents, ask peers | open |
| A member cannot explain some code | failed defense | `docs/walkthrough.md`, practice recodes | open |

## Blocking points met
- The center cell is inside the "42" on even widths: start one cell left.
- The window size was read as the screen size after a level change.
- Audio errors on machines without sound: only display and fonts start.
- Ghosts shaking in far corners: no turning back while fleeing.
