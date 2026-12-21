# Adapting the code for your AI tool: the steps

The agent guide (`AGENTS.md`, section 11b) sends the assistant here before it changes any code to fit its AI tool.
Follow every step, in order.

1. **Stop and explain.** Tell the owner what happened, what you think the cause is, and the smallest change that
   would fix it. Wait for their yes. Never change the owner's rules (section 3) unless they ask for that change.
2. **Branch.** From an up-to-date `main`: `git switch main && git pull`, then `git switch -c <tool>/<short-change>`,
   where `<tool>` names your AI tool in lowercase (Antigravity uses `antigravity`). Use lowercase words joined by
   hyphens that say what changes, for example `antigravity/gmail-date-format` or `antigravity/skill-search-pagesize`.
   One change per branch.
3. **Change as little as possible.** Keep the code's style: comments that explain why, standard library only.
   Add or update a test that shows the problem and its fix.
4. **Write it down in the log.** Add an entry at the top of the list in
   [`docs/antigravity-adaptations.md`](antigravity-adaptations.md) (the log of every tool adaptation), in this form:

   ```
   ### YYYY-MM-DD · <tool>/<short-change>
   - **What changed:** one or two sentences.
   - **Why:** what happened in your tool, in your own words (no email text, names or companies).
   - **Files:** every file you changed.
   - **How it was tested:** the commands you ran and what they showed.
   ```

5. **Test.** `python3 -m unittest discover -s tests` and `python3 demo/generate.py` must both pass. If they do
   not, fix the change or tell the owner; never skip or weaken a test to get a pass.
6. **Check for private data.** `git status` must show no file under `data/` or `inbox/`. Read your diff
   (`git diff main`): it must contain no real company, recruiter, email address, Gmail text or personal detail.
   The demo data is fictional; use it for examples.
7. **Commit and offer it back.** Commit on your branch with a message that says what changed and why. With the
   owner's yes, push **only that branch**: `git push -u origin <tool>/<short-change>`. Then open a pull request
   from it to `main` (`gh pr create --base main --head <tool>/<short-change>`, with the log entry as its
   description) and give the owner its link. The code repository's maintainer reviews and merges it. Never commit
   to or push `main`, never force-push, never merge, never put the owner's data in the code repository. If GitHub
   refuses the push, stop and tell the owner; do not look for another route.
8. **Keep working meanwhile.** Until the pull request is merged, the owner's daily runs can use the branch you
   are on: `data/` is a separate repository, so switching code branches never touches the records. After the
   merge: `git switch main && git pull`, then delete the branch (`git branch -d <tool>/<short-change>`).
