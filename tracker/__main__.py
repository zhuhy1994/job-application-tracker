"""``python -m tracker``: see :mod:`tracker.cli`."""

import sys

# Checked before anything else is imported, so an old Python gets a plain message instead of a syntax error.
if sys.version_info < (3, 9):
    sys.exit(
        "The tracker needs Python 3.9 or newer; this is Python %d.%d. See 'Requirements' in README.md."
        % sys.version_info[:2]
    )

from .cli import main  # noqa: E402

sys.exit(main(sys.argv[1:]))
