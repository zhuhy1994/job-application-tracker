# Antigravity extras for the job application tracker

Antigravity loads `AGENTS.md` and this file together in every conversation in this workspace. **`AGENTS.md` is the
whole operating guide** (sections 1 to 12: ground rules, records, syncs, search rounds, bug log, self-review and the
timed change log), and section numbers anywhere in the tracker's files refer to it. This file adds only what is
specific to Gemini in Google Antigravity. Where the two seem to differ, the ground rules in `AGENTS.md` section 1
win. (This file must not include `AGENTS.md` with `@[...]`: Antigravity already loads it, and including it would
load the guide twice and push both past Antigravity's size limits.)

## 1. Gmail in Antigravity (read-only)

- **Gmail plugin CLI (the default here):** use only `gmail readonly` subcommands (`labels`, `get-label`,
  `threads`, `stream thread`, `get-thread`). Never run any `gmail mutate` command.
- **Google's Gmail MCP server (the alternative):** use only `search_threads`, `get_thread` and `list_labels`.

The exact calls for a sync and a search round are in the `gmail-sync` and `search-round` skills.

## 2. Code adaptations: the `antigravity/` branch

The tracker was first built with a different assistant (Claude), and Antigravity runs it differently. When
something is new, unknown or does not work here, follow `AGENTS.md` section 11b with `<tool>` = `antigravity`:
branches are named `antigravity/<short-change>` (for example `antigravity/gmail-date-format`), the log entry
goes at the top of `docs/antigravity-adaptations.md` with the heading `### YYYY-MM-DD ·
antigravity/<short-change>`, and you push only that branch and open a pull request. Never commit to or push
`main`, never force-push, never merge.

## 3. The tracker view in Antigravity

`open_tracker` and `check_tracker_view` come from the **job-tracker plugin**. `open_tracker` opens the dashboard in
the side panel; the owner can also open it as a full page. If the tool is not there, the plugin is not installed or
not running: first restart the server (the table below), then, if it is still missing, say so and point to
`docs/antigravity-setup.md` section 8. If the panel stays blank, run
`check_tracker_view` as `AGENTS.md` section 9a says. The browser version, `python3 -m tracker serve data`, still
exists, but offer it only when the owner asks for a way outside Antigravity.

## 4. When something goes wrong in Antigravity

These rows add to the table in `docs/troubleshooting.md` (`AGENTS.md` section 10).

| Message | What to do |
|---|---|
| `open_tracker` missing, or the view says it can't reach the tracker | Customizations > Installed > job-tracker > MCP: restart the server. If it still fails, read the error there and tell the owner (usually `python3` or the tracker folder was not found). |
| Gmail tool asks you to sign in again (or returns 403 insufficient scope) | For the Gmail plugin CLI, show the plugin card or point the owner to Customizations > Installed > Gmail > Accounts (ensure the Gmail access checkboxes are ticked on Google's consent screen). For the Gmail MCP server: Customizations > Installed > MCP Servers > Authenticate next to gmail. |

Setting up Antigravity on a Mac, including the plugin and Gmail: `docs/antigravity-setup.md`.
