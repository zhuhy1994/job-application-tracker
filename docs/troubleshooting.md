# When something goes wrong: the agent's table

The agent guide (`AGENTS.md`, section 10) sends the assistant here when a command refuses or fails. Find the
message, do what the row says. Tool-specific rows (where to restart a server or sign in again) are in that tool's
extras file: `GEMINI.md` for Antigravity, `CLAUDE.md` for Claude Code.

| Message | What to do |
|---|---|
| `another run holds the lock` | Ask the owner whether another conversation is updating. If not, `sync abort data`, then start again. |
| `uncommitted changes from an earlier run` | Something was left half-done. Show the owner `git -C data status`; with their yes, `sync abort data`. |
| `on branch '...', expected 'main'` | Show the owner; with their yes, `git -C data switch main`. |
| `origin is ..., but the profile's data_repo is ...` | Stop. The data folder points at the wrong repository. Ask the owner. |
| `this is the code repository` | You passed the wrong folder. The data folder is `data`. |
| `email content must not be stored` | Remove the named field or long text from the record, then `sync finish` again. |
| A command crashes, or a check or report looks wrong when the records are right | A bug in the code: log it (section 11a) and tell the owner. Do not change the code. |
| `ERROR` lines from validation | Fix each named record (the message says what is wrong). Never delete records to make errors go away. |
| `the push was rejected` | The data repository changed somewhere else. Never force-push. Stop and tell the owner; the commit stays safe locally. |
| `the push failed` (network, sign-in or permission) | The commit is safe locally and the lock stays. Once the connection works, run `sync finish data` again: it pushes the waiting commit. If it fails the same way twice, tell the owner. |
| `open_tracker` missing, or the view says it can't reach the tracker | Restart the tracker's MCP server in your tool's settings (your tool's extras file says where). If it still fails, read the error there and tell the owner (usually `python3` or the tracker folder was not found). |
| Gmail tool asks you to sign in again (or returns 403 insufficient scope) | Ask the owner to sign in to Gmail again in your tool's settings, allowing read access (your tool's extras file says where). |
