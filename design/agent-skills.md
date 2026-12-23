# Skills and tools for AI agents

The tracker is run by an AI assistant, so part of the repository is written for agents rather than people. This page
lists what is there, which tools it works with, and how to use it.

## Agent guides

| File | Read by | What it holds |
|---|---|---|
| [`AGENTS.md`](../AGENTS.md) | Codex, Cursor, GitHub Copilot, Google Antigravity and other tools that read `AGENTS.md` | the whole operating guide: ground rules, records, syncs, search rounds, logging bugs, self-review |
| [`CLAUDE.md`](../CLAUDE.md) | Claude Code | loads `AGENTS.md` and adds Claude Code's extras |
| [`GEMINI.md`](../GEMINI.md) | Gemini in Google Antigravity, together with `AGENTS.md` | Antigravity's extras: its Gmail tools, its branch names, its panel |

Each guide stays under 24,000 bytes, Antigravity's limit for a rule file, and a test checks it (R13).

## Skills

Four skills in [`.agents/skills/`](../.agents/skills/), each a `SKILL.md` file: a short header with the skill's
name and when to use it, then the steps. This is the skill format that Claude Code and Antigravity both use.

| Skill | Use it when | What it does |
|---|---|---|
| [`gmail-sync`](../.agents/skills/gmail-sync/SKILL.md) | the owner says "sync", "check my email" or reports news | reads one Gmail label, read-only, and updates one record per application |
| [`role-research`](../.agents/skills/role-research/SKILL.md) | a conversation about one role, recruiter or company ends | saves it as a lead with its facts and open questions, after a duplicate check |
| [`search-round`](../.agents/skills/search-round/SKILL.md) | the owner asks to find jobs | reads job-alert emails, searches the boards, filters hard and logs every posting assessed |
| [`design-review`](../.agents/skills/design-review/SKILL.md) | before changing the dashboard, the demo or the README, or when asked whether a screen follows the rules | checks the change rule by rule against [`README.md`](README.md) in this folder, with measured evidence, and names rules that do not fit |

**How each tool loads them.** Antigravity loads skills from `.agents/skills/` by itself, and so do
[OpenAI Codex](https://developers.openai.com/codex/skills) and
[Gemini CLI](https://geminicli.com/docs/cli/skills/) (their own docs, read 23 Dec 2026). Claude Code loads skills
from `.claude/skills/`, so `CLAUDE.md` tells it to open the matching file here before each kind of work. Any other
tool: open the skill file before that work (`AGENTS.md` says so).

## Tools over MCP

`python3 -m tracker mcp data` starts the tracker's MCP server. It serves the dashboard as an MCP App, so a host that
draws MCP Apps shows it in a panel, and four tools:

| Tool | What it does |
|---|---|
| `open_tracker` | opens the dashboard in the side panel |
| `check_tracker_view` | opens a four-step test page that names the first step a blank panel fails on |
| `tracker_data` | the records the dashboard draws (used by the dashboard itself) |
| `set_posting_status` | marks a posting Not a good fit, Not applying now or Posting gone, as one small checked sync |

`--readonly` turns the one edit off. For Antigravity, [`antigravity-plugin/`](../antigravity-plugin/) installs the same
server as a plugin ([`docs/antigravity-setup.md`](../docs/antigravity-setup.md), section 8).

## Without an agent tool

`python3 -m tracker serve data` shows the same dashboard in a local browser, and `python3 -m tracker site` turns
made-up data into the one-page live demo.
