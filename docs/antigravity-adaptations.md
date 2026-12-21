# Antigravity adaptations

The tracker was first built and run with Claude. Google Antigravity's Gemini agent runs it differently, so every
change made to fit Antigravity is recorded here: what changed, why, which files and how it was tested.

**Bugs in the tracker's own code are not fixed by the agent.** It logs each one in the private data
repository, in `issues/tracker-issues.md` (date and local time, severity, what happened, the command and the
file and function, how to reproduce it, a suggested fix), and the entry is pushed with the next sync. The
maintainer fixes it in this repository, with a test, and marks the entry fixed. Entries describe the code only, never the job
search. Full rules: [`AGENTS.md`](../AGENTS.md), section 11a.

**How an Antigravity adaptation is made** (the agent's full steps are in [`AGENTS.md`](../AGENTS.md), section 11b, and
[`docs/adapting-the-code.md`](adapting-the-code.md)):

1. When something is new, unknown or does not work in Antigravity, the agent explains it to the person it works
   for and waits for their yes.
2. It works on a new branch named `antigravity/<short-change>`, one change per branch, never on `main`.
3. It adds an entry at the top of the list below, runs the tests and the demo, and checks that no personal data
   is in the diff.
4. With a yes, it pushes only that branch to this repository and opens a pull request to `main`. The maintainer
   reviews and merges. The agent never pushes `main`, never force-pushes and never merges, and job-search data
   never enters this repository.

Entry format:

```
### YYYY-MM-DD · antigravity/<short-change>
- **What changed:** one or two sentences.
- **Why:** what happened in Antigravity.
- **Files:** every file changed.
- **How it was tested:** the commands run and what they showed.
```

### 2026-12-15 · tracker view inside Antigravity
- **What changed:** the original interactive dashboard now ships with the tracker (`tracker/app/dashboard.html`)
  and opens inside Antigravity as an MCP App: a stdio MCP server (`python3 -m tracker mcp DATA`) packaged as an
  Antigravity plugin (`antigravity-plugin/`), whose `open_tracker` tool shows the page in the side panel and as a
  full page. The same page is served in a browser by `python3 -m tracker serve DATA`. A small bridge
  (`tracker/app/bridge.js`) gives the page the same data interface it had in its original host, so the page
  itself is unchanged apart from two labels that now come from the profile. `sync finish`'s last steps became
  `finish_run()`, shared with the view's saves; `doctor` no longer judges the `status.json` it is about to rewrite.
  Priority groups in the profile can carry a `label`.
- **Why:** the person using Antigravity wanted the same app view as the original, inside Antigravity rather than
  in a separate browser. Antigravity shows MCP Apps (`ui://` HTML resources, `text/html;profile=mcp-app`) in its
  app from version 2.34.0. The official MCP Python SDK needs Python 3.10, so the server is written with the
  standard library to keep Python 3.9 and no dependencies.
- **Differences from the original, forced by the new host:**
  - The original updated live from its database. Here the page reloads its data each time it opens, when its
    window comes back into focus and every minute while it is visible. Changes from a sync show within a minute.
  - Each status change is its own commit and push (a few seconds), not an instant database write. If a sync holds
    the lock, the change is refused and the menu goes back, with the same message the original showed.
  - Antigravity blocks outside content by default, so the font host is declared in the page's security settings.
    If it is still blocked, the page falls back to the system font.
  - Everything personal on the page comes from `meta/profile.json`: the time zone the dates are in, the tracks
    and their descriptions, the priority group names, the names of the postings sources and the Gmail label.
  - The original's browser tests drove the page against the owner's real data, so they are not in this
    repository. The page was checked here by loading it in a scripted browser (jsdom) through both servers:
    tiles, groups and the postings menus render, a status change makes one commit, and nothing logs an error.
- **Not yet confirmed in Antigravity itself:** installing a local plugin from the app's own screens (the docs
  describe the `agy` command); whether the app finds `python3` and git's saved GitHub login when it starts the
  server; the exact place the full-page view appears.
- **Files:** `tracker/app/` (new), `antigravity-plugin/` (new), `tracker/cli.py`, `tracker/config.py`,
  `pyproject.toml`, `tests/test_app.py`, `GEMINI.md`, `docs/antigravity-setup.md`, `docs/manual.md`,
  `docs/going-public.md`, this README.
- **How it was tested:** `python3 -m unittest discover -s tests` (new `test_app.py`: saves and clears with a real
  git remote, refusals leave nothing behind, a running sync keeps its lock, read-only mode, the MCP protocol over
  stdio, the plugin launcher, the browser server's key, host and origin checks), `python3 demo/generate.py`, and
  the jsdom checks above.

### 2026-12-15 · antigravity/gmail-cli-plugin
- **What changed:** Updated the `gmail-sync` skill, `GEMINI.md`, and `docs/antigravity-setup.md` to support
  Antigravity's official Gmail plugin CLI (`gmail readonly labels`, `get-label`, `threads`, `stream thread --format minimal`,
  and `get-thread`) alongside the Gmail MCP server instructions, plus guidance for Google's granular OAuth scope
  checkboxes.
- **Why:** In Antigravity, the installed Gmail integration is the official Gmail plugin CLI rather than an MCP
  server exposing `search_threads`/`get_thread`/`list_labels`, and `gmail readonly threads` returns only thread IDs
  (no message count, date, or `--page-token`), so producing `inbox/seen.txt` requires pairing `threads --max` with
  `stream thread --format minimal`.
- **Files:** `.agents/skills/gmail-sync/SKILL.md`, `GEMINI.md`, `docs/antigravity-setup.md`, `README.md`.
- **How it was tested:** `python3 -m unittest discover -s tests` (386 checks pass) and `python3 demo/generate.py`
  (doctor reports data, reports and ledgers agree); verified `gmail readonly labels`, `get-label`, `threads --max`,
  and `stream thread --format minimal` against a live Gmail label.

### 2026-12-15 · first Antigravity version
- **What changed:** storage moved from a hosted database to one JSON file per record in a private git repository,
  wrapped in `sync begin` / `sync finish` with a lock file. The workflow that used to be split across two chats
  (one collecting from Gmail and research, one rebuilding the tracker) became one guide, `GEMINI.md`, plus three
  skills in `.agents/skills/`. Gmail reading uses Google's Gmail MCP server (`search_threads`, `get_thread`).
  `lead` now accepts the data folder so the profile's company aliases apply.
- **Why:** Antigravity reads workspace rules from `GEMINI.md` (24 KB limit per file) and skills from
  `.agents/skills/<name>/SKILL.md`, and several conversations can share one workspace. One guide with a lock lets
  any conversation do any job without two of them writing at once. Git gives the second reader of the data a
  history and a pull, which the hosted database could not.
- **Files:** `tracker/` (all modules), `GEMINI.md`, `.agents/skills/*`, `docs/antigravity-setup.md`,
  `docs/manual.md`, `tests/test_gitops.py`, `tests/test_core.py`.
- **How it was tested:** `python3 -m unittest discover -s tests` (386 checks pass), `python3 demo/generate.py`
  (doctor reports data, reports and ledgers agree), and an empty data repository checked with `check`, `build`
  and `doctor`. Not yet run inside Antigravity itself: the first real run is the next test.
