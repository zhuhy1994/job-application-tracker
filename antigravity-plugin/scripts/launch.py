"""Start the job tracker's MCP server for Antigravity.

Antigravity runs this file from its own copy of the plugin, so the file first finds the tracker code:

1. the folder in the ``TRACKER_HOME`` environment variable, if set;
2. the repository this file sits in, when it is run from a clone (``antigravity-plugin/scripts/launch.py``);
3. ``~/job-search/job-application-tracker``, the folder the setup guide uses.

The data folder is ``TRACKER_DATA`` if set, otherwise ``data/`` inside the tracker folder. Any arguments are passed
on, so ``launch.py --readonly`` gives a view that cannot change anything.
"""

import os
import sys


def tracker_home():
    # realpath, not abspath: when the plugin folder is linked into ~/.gemini/config/plugins/, the link's own
    # location says nothing about where the code lives; the resolved path points back into the clone.
    here = os.path.dirname(os.path.realpath(__file__))
    candidates = [
        os.environ.get("TRACKER_HOME"),
        os.path.dirname(os.path.dirname(here)),
        os.path.expanduser("~/job-search/job-application-tracker"),
    ]
    for c in candidates:
        if c and os.path.isfile(os.path.join(c, "tracker", "__init__.py")):
            return os.path.abspath(c)
    sys.exit(
        "job-tracker: could not find the tracker code. Install the plugin from inside the cloned repository (or "
        "link to it), or set TRACKER_HOME to the folder that holds the code."
    )


def main():
    home = tracker_home()
    data = os.environ.get("TRACKER_DATA") or os.path.join(home, "data")
    sys.path.insert(0, home)
    import tracker  # noqa: E402  (found only once the folder is on the path)

    return tracker.main(["mcp", data] + sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
