# PyInstaller build script: `make package`
#   dist/pac-man/              the game folder (executable + config)
#   dist/pac-man-<system>.zip  the same folder zipped, to upload to itch.io
# PyInstaller builds only for the system it runs on.
import shutil
import sys
from pathlib import Path

analysis = Analysis(  # noqa: F821
    ['pac-man.py'],
    pathex=[SPECPATH],  # noqa: F821
    hiddenimports=['mazegenerator'],
)
pyz = PYZ(analysis.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name='pac-man',
    console=False,
)
COLLECT(exe, analysis.binaries, analysis.datas, name='pac-man')  # noqa: F821

# Files the player reads or edits go next to the executable.
folder = Path(DISTPATH) / 'pac-man'  # noqa: F821
for name in ('config.json', 'INSTRUCTIONS.txt'):
    shutil.copy(Path(SPECPATH) / name, folder / name)  # noqa: F821

system = {'win32': 'windows', 'darwin': 'macos'}.get(sys.platform, 'linux')
shutil.make_archive(
    str(Path(DISTPATH) / f'pac-man-{system}'), 'zip',  # noqa: F821
    root_dir=folder)
