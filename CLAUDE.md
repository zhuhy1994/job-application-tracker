@AGENTS.md

# Claude Code extras for the job application tracker

Claude Code loads `AGENTS.md` through the line above: it is the whole operating guide (sections 1 to 12), and
section numbers anywhere in the tracker's files refer to it. This part adds only what is specific to Claude Code.

## Skills

The four skills live in `.agents/skills/` (`gmail-sync`, `role-research`, `search-round`, `design-review`), not in
`.claude/skills/`, so Claude Code does not load them by itself. Before a sync, a research save, a search round or a
change to the dashboard, read the matching `.agents/skills/<name>/SKILL.md` in full and follow it.

## Gmail

Use whichever Gmail connector this session has **only to search, list and read**, as `AGENTS.md` section 1 says
(for Google's Gmail MCP server: `search_threads`, `get_thread`, `list_labels`). Never call a tool that sends,
drafts, labels, moves or deletes mail. With no Gmail connector, the owner reports news in chat and you record it
(`AGENTS.md` section 5, last paragraph).

## The tracker view

The `open_tracker`, `check_tracker_view` and `set_posting_status` tools come from the tracker's MCP server, started
with `python3 -m tracker mcp data` from this folder. If they are missing, the server is not configured for this
project: say so. If the server stops answering, restart it from `/mcp`.

## Code adaptations

Follow `AGENTS.md` section 11b with `<tool>` = `claude`: branches are named `claude/<short-change>`.
