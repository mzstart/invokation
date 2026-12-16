"""Entry point: `python3 <skill>/invokation <command>`."""

import sys
from pathlib import Path

# Running a directory puts the directory itself first on sys.path; replace it with its parent
# so the modules are imported as the `invokation` package (works through the skill symlink).
sys.path[0] = str(Path(__file__).resolve().parent.parent)

from invokation.cli import main  # noqa: E402

sys.exit(main(sys.argv[1:]))
