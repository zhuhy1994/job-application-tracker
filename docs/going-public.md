# Checklist for making the repository public

The repository starts private. Do these in one sitting when it goes public, in this order. Each step is on
GitHub's website and needs the repository owner.

1. **Check that nothing private is in it.** On the `main` branch, search the code for real names, companies, email
   addresses and links to private documents. The demo data in `demo/data/` is fictional and is meant to be public.
   Real job-search data lives only in private data repositories, which stay private.
2. **Make it public.** Settings > General > Danger Zone > Change repository visibility > Make public.
3. **Protect `main`.** Settings > Rules > Rulesets > New ruleset > New branch ruleset (or Settings > Branches >
   Add classic branch protection rule):
   - target branch: `main`, with enforcement status **Active**;
   - **Require a pull request before merging**, so every change, including those from collaborators' agents,
     arrives as a pull request;
   - **Require status checks to pass**, choosing the four `tests` jobs (`linux (3.9)`, `linux (3.13)`,
     `macos-system-python`, `strangers`);
   - **Block force pushes**;
   - **Restrict deletions**.
4. **Check it worked.** Try `git push origin main` from a clone with a local commit: GitHub should refuse it.
5. **Tidy the front page.** Settings > General: confirm the description, and add topics such as `python`,
   `job-search`, `gmail`, `ai-agents`, `antigravity`.
6. **Make it usable with other AI tools.** Done, in the go-public pull request:
   - the three guides are in place: `AGENTS.md` is the one agent guide (read by Codex, Cursor, Antigravity and
     others), `CLAUDE.md` loads it and adds Claude Code's extras, `GEMINI.md` adds Antigravity's extras (Antigravity
     loads it with `AGENTS.md`); `tests/test_guides.py` keeps each under Antigravity's 24,000-byte limit;
   - the README has a section, "Use it with your own AI tool", that covers Claude Code, Codex, Gemini and running it
     with no AI at all (the `python3 -m tracker` commands and the rebuilt dashboard file, `reports/dashboard.html`).

7. **Turn on the live demo.** Settings > Pages > Build and deployment > Source: GitHub Actions. Then Actions >
   demo site > Run workflow. The README's "Try the live demo" link works once that run has finished.

Rulesets and branch protection are free on public repositories. On a private repository under a free account they
need a paid plan, which is why this waits until the repository is public.
