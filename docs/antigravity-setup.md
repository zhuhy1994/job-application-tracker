# Setting up the tracker on a Mac with Google Antigravity

This guide sets up the tracker for one person on their own Mac, run by the Gemini agent in
[Google Antigravity](https://antigravity.google/). At the end, the agent reads your job emails, keeps the records
in your own **private** GitHub repository, and rebuilds your reports and dashboard after each update.

Plan for about an hour. Steps marked **(you)** need you at the keyboard; the agent never does them.

## What goes where

```
~/job-search/job-application-tracker/     the code (this repository): you pull updates; fixes go on antigravity/* branches
  AGENTS.md, GEMINI.md, .agents/skills/   the agent's instructions, loaded automatically by Antigravity
  data/                                   YOUR private data repository, cloned here: the only place data is written
    issues/tracker-issues.md              bugs the agent found in the code, for the maintainer
  inbox/                                  scratch files for a run (never committed)
```

Your data never enters the code repository: `data/` and `inbox/` are listed in its `.gitignore`, the tool refuses
to commit anywhere except the repository named in your profile, and the agent never pushes the code
repository's `main` branch. When something must change for Antigravity, the agent proposes it on its own
`antigravity/...` branch and offers it back as a pull request (section 10).

## 1. Tools on the Mac (you)

1. **Check Python first.** Open **Terminal** and run `python3 --version`. It must print `Python 3.9` or higher
   (see [Requirements](../README.md#requirements)). If the command is missing, or the Mac offers to install
   developer tools, run `xcode-select --install`: it installs Apple's command line tools, which include `python3`
   and `git`. Then run `python3 --version` again. `git --version` should also print a version.
2. Install the **GitHub CLI** from [cli.github.com](https://cli.github.com/) (the macOS installer), then run:
   ```
   gh auth login        # GitHub.com, HTTPS, "Login with a web browser"
   gh auth setup-git    # lets git use the same sign-in
   git config --global user.name "Your Name"
   git config --global user.email "the email on your GitHub account"
   ```
3. Install **Antigravity** from [antigravity.google](https://antigravity.google/) and sign in with your Google
   account (a personal Gmail account works on the free plan).

## 2. Get the code and your data (you)

You need read access to the code repository (or it must be public) and write access to your private data
repository. Write access to the code repository as well lets the agent propose fixes on its own branches
(section 10). Replace `OWNER/DATA-REPO` with your data repository:

```
mkdir -p ~/job-search && cd ~/job-search
git clone https://github.com/zhuhy1994/job-application-tracker.git
cd job-application-tracker
git clone https://github.com/OWNER/DATA-REPO.git data
python3 -m tracker check data
```

`check` should print `0 errors`. To see what a working tracker looks like first, run
`python3 demo/generate.py /tmp/tracker-demo` and open `/tmp/tracker-demo/reports/dashboard.html`.

## 3. Your profile (you)

Open `data/meta/profile.json` in any editor and set at least:

| Key | Set it to |
|---|---|
| `owner` | your name as you want it on the reports |
| `utc_offset_hours` | your time zone (8 for Singapore, 0 for London in winter) |
| `region` | `"sg"` in Singapore (adds its job boards, schemes and time zone), otherwise leave it out |
| `window_start` | the first day of your job search (`YYYY-MM-DD`) |
| `gmail_label` | the Gmail label from step 4, for example `Job applications` |
| `data_repo` | `OWNER/DATA-REPO`, exactly as on GitHub |

The other keys (aliases, priority groups and so on) are explained in `docs/manual.md`, section 2; you can fill them
in later. Then save the profile to GitHub:

```
git -C data add meta/profile.json
git -C data commit -m "Set up my profile"
git -C data push
```

## 4. A Gmail label for job emails (you)

The agent reads one label and nothing else.

1. In Gmail on a computer, create a label, for example **Job applications**.
2. Create a filter (search options > Create filter) that applies the label. A good start, in **Has the words**:
   ```
   from:(linkedin.com OR jobstreet.com OR greenhouse.io OR lever.co OR myworkday.com OR smartrecruiters.com OR ashbyhq.com OR workable.com OR icims.com OR successfactors.com) OR subject:("your application" OR "application received" OR "thank you for applying" OR "interview")
   ```
   Tick **Apply the label** and **Also apply filter to matching conversations**.
3. Over the first weeks, label by hand any job email the filter missed, and tell the agent the next time you sync.

## 5. Install Antigravity and open the workspace (you)

Checked against the [Antigravity docs](https://antigravity.google/docs/getting-started/) on 15 December 2026.
Menu names can change between versions.

1. Go to [antigravity.google/download](https://antigravity.google/download). Choose **Download for Apple
   Silicon** or **Download for Intel** (Apple menu > **About This Mac** shows which chip the Mac has). macOS 13
   or later is needed.
2. Open `Antigravity.dmg` and drag **Antigravity** into **Applications**. Open it from Applications.
   Use this standalone app. The Antigravity that opens from inside the Gemini Mac app looks the same but does not
   load the tracker's side panel (it stays blank white).
3. **Sign in** with your Google account in the browser window that opens.
4. At **What best describes your work?**, click **Skip** (this keeps the standard Software Engineering layout).
   Accept **Terms & Data Use**. Ignore the starter prompts and the offer to bring over a setup from other tools.
5. Open **Settings** (`Cmd` + `,`) > **General** > **Global Permissions** > **Permission Preset** and choose
   **Request Review**. It is the default: the agent asks before anything sensitive. Never choose **Turbo**.
6. Create the workspace: click the **New Project** icon (a folder with a plus sign) in the left sidebar >
   **Add Folder** > choose `~/job-search/job-application-tracker` > **Create**. Add only this one folder: `data/`
   is inside it.

## 6. Connect Gmail to Antigravity (you)

Antigravity ships an official **Gmail** plugin (CLI: `gmail readonly ...`), which is the simplest way to connect:

1. Open **Customizations** in the left sidebar (or Marketplace), add the **Gmail** plugin, and open its
   **Accounts** tab to sign in with the Google account whose Gmail the tracker will read.
2. On Google's consent screen, tick the Gmail permission checkboxes before clicking **Continue** (otherwise
   Gmail returns `403 ACCESS_TOKEN_SCOPE_INSUFFICIENT`). The tracker only ever runs `gmail readonly` commands and
   never sends, drafts, labels, or deletes mail.

**Alternative — Gmail MCP server:** If you prefer Google's Gmail MCP server instead of the plugin, follow
[Configure the Gmail MCP server](https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server):

1. On that page, open the **personal mode** quick-setup link and sign in with the Google account whose Gmail the
   tracker will read. In the Google Cloud console:
   - create a project (or pick one you already have);
   - give the client a name, for example `Job tracker`;
   - under **Authorized redirect URIs**, add `https://antigravity.google/oauth-callback`;
   - leave **Use this client for an AI-powered agent** selected;
   - accept the policy and continue. Copy the **Client ID** and **Client Secret** somewhere safe for a minute.
2. In Antigravity, click **Customizations** in the left sidebar > **Installed** > scroll to **MCP Servers** >
   **Copy Config File Path**. (Google's page names the file `~/.gemini/config/mcp_config.json`; if the button
   gives a different path, use the button's.)
3. In Finder: **Go** > **Go to Folder**, paste the path, and open the file with **TextEdit**. If the file does not
   exist, create it there. Make it contain (with your two values; if other servers are already listed, add
   `"gmail": {...}` beside them):
   ```json
   {
     "mcpServers": {
       "gmail": {
         "serverUrl": "https://gmailmcp.googleapis.com/mcp/v1",
         "oauth": {
           "clientId": "YOUR_CLIENT_ID",
           "clientSecret": "YOUR_CLIENT_SECRET"
         }
       }
     }
   }
   ```
   In TextEdit use **Format** > **Make Plain Text** before saving. Keep this file private: never put it in either
   repository.
4. Back in **Customizations** > **Installed** > **MCP Servers**: if `gmail` does not appear, use **Refresh**, or
   **Restart** from the server's **⋮** menu. Click **Authenticate** next to `gmail`, sign in in the browser, copy
   the code, paste it into **Enter authorization code**, and click **Submit**. A **Sign out** button next to the
   server means it worked.
5. Google notes that this kind of sign-in can last only about an hour. If the agent later says Gmail needs signing
   in again, repeat step 4.

## 7. First run, and the permission prompts

1. Open the project and type: **"Run the tracker check and tell me what you see."** Press `Enter`.
2. If Antigravity asks for **Local mode** or **New worktree mode**, choose **Local mode**. A worktree is a
   separate copy of the code without your `data/` folder, so the tracker would find no data there.
3. The agent asks before it runs a command that needs the network (every sync pulls and pushes your data
   repository). When it asks to run a command that starts with `python3 -m tracker`, choose the option that
   **always allows commands that start with `python3 -m tracker`**. Say **no** to any `git push` of `main`, any
   `--force`, and anything you don't recognise.
4. When the agent first uses Gmail: for the **Gmail plugin**, `gmail readonly` commands are read-only and safe to
   allow. Choose "always allow" only for commands that start with `gmail readonly`, never for every `gmail`
   command, and never approve `gmail mutate`: the plugin's Google sign-in also grants sending, so this prompt is
   what keeps it read-only. For the **Gmail MCP server**, allow `search_threads`, `get_thread` and
   `list_labels` (always) and deny every other Gmail tool.
5. Then say: **"Sync my job emails."** The first sync reads every labelled thread since your start date, so it
   takes a while; later ones read only what changed. At the end the agent runs `sync finish`, which commits and
   pushes to your data repository, and tells you what changed.
6. Check: open `data/reports/dashboard.html` (`open data/reports/dashboard.html` in Terminal), and on GitHub your
   data repository shows a new commit.

## 8. The dashboard inside Antigravity (you)

The tracker comes with its interactive dashboard: status tiles, weekly activity, monthly outcomes, every
application with filters, the postings log and the key. Antigravity shows it in the side panel or as a full page
(this needs the Antigravity app 2.34.0 or later: **Antigravity** menu > **About**). Set it up once, with A, or A2 if there is no
`agy` command.

**A. Install the plugin (recommended).** In Terminal:

```
agy plugin install ~/job-search/job-application-tracker/antigravity-plugin
```

Then in Antigravity: **Customizations** > **Installed**. **job-tracker** should be listed and switched on.

**A2. No `agy` command? Put the plugin folder where Antigravity looks.** Antigravity loads plugins from
`~/.gemini/config/plugins/`. A link keeps the plugin up to date with every `git pull`. Run these from the folder
where you cloned the tracker (change the first line if you cloned it somewhere else):

```
cd ~/job-search/job-application-tracker
mkdir -p ~/.gemini/config/plugins
ln -s "$PWD/antigravity-plugin" ~/.gemini/config/plugins/job-tracker
```

Quit Antigravity fully and open it again; plugins take effect in new conversations.

**Do not also list it in `mcp_config.json`.** An earlier version of this guide offered that as a fallback. A bare
MCP server entry runs the tools, but it was the setup in use when the dashboard stayed a blank white panel, and
Antigravity's documentation packages views inside plugins, so use the plugin. If you added a `"job-tracker"` entry beside `"gmail"`, remove it (and the comma before it), save, and
restart Antigravity.

**If the panel is blank or shows a notice.** First check which Antigravity is open: it must be the standalone app
from Applications (section 5), not the one opened from the Gemini Mac app, which leaves the panel white. After any
`git pull` of the code, restart the plugin's server
(**Customizations** > **Installed** > **job-tracker** > **MCP** > **More actions** > **Restart**), then open the
view again. A notice at the top of the panel names what failed; copy its text into the bug log. If the panel stays
blank, ask the agent to **"check the tracker view"**: the `check_tracker_view` tool opens a small test page in the
side panel with four lines, and the first one marked *failed* is where the tracker stops:

| What the check panel shows | What it means |
| --- | --- |
| Nothing at all (white) | Antigravity did not load the page into the panel. Check **Antigravity** menu > **About** shows the Antigravity app 2.34.0 or later (the editor and the command line do not show these views), and that the plugin is installed as above. |
| Step 2 failed | The panel loaded the page but blocked its script. |
| Step 3 failed | The page ran but Antigravity did not answer its handshake. |
| Step 4 failed | Antigravity answered, but the tracker data did not arrive; the line says why. |
| All four passed | The view works; open the tracker again. |

For more detail, the app's developer tools show the panel's own errors: **Help** > **Toggle Developer Tools** (or
`Cmd` + `Option` + `I`), the **Console** tab, and in its context menu at the top (it reads `top`) pick the panel's
frame. Red lines there, especially ones that mention *Content Security Policy*, are what to copy into the bug log.

**Open it.** In a conversation, say **"Open my job tracker"**. The dashboard opens in the side panel; look for a
full-page version under the plugin's name in the left sidebar.

**What you can do there.** Everything the dashboard shows is read from `data/`. In the **Postings log**, under
**Not applied**, each posting has a menu: **Not a good fit**, **Not applying now**, **Posting gone**, or clear it.
A choice is saved to your data repository on GitHub straight away (one small commit). Applications themselves
(replies, interviews, rejections) still change only when the agent syncs your Gmail. If the menu jumps back with
"Couldn't save that status, so it was undone", a sync was running at that moment: try again when it finishes.

**Without Antigravity.** In Terminal, `cd ~/job-search/job-application-tracker && python3 -m tracker serve data`
opens the same dashboard in your browser. Leave Terminal open while you use it; `Ctrl` + `C` stops it.

**If it does not open.** **Customizations** > **Installed** > **job-tracker** > **MCP**: restart the server and
read any error shown there. The usual causes are a tracker folder somewhere other than
`~/job-search/job-application-tracker` (set it with an `"env": {"TRACKER_HOME": "/path/to/folder"}` line in the
entry) or a missing `python3` (section 1, step 1).

## 9. Everyday use

| Say | The agent |
|---|---|
| "Sync my job emails" (about weekly) | runs the Gmail sweep (skill: gmail-sync) |
| "I applied to Acme for the analyst role today" / "Acme rejected me" | updates the record and syncs |
| "Look at this role: (paste the posting)" ... "save this" | checks for duplicates, saves a lead (skill: role-research) |
| "Find me new operations roles" | runs a search round and logs it (skill: search-round) |
| "Open my job tracker" | opens the dashboard in the side panel (section 8) |
| "Where do things stand?" | reads `reports/brief.md` |

One long conversation or several separate ones both work: everything is in the files, and the lock taken by
`sync begin` stops two conversations from changing the data at once.

## 10. Keeping the code up to date, and fixing it for Antigravity

**Updates (you).** When a new version of the tracker is released, pull it yourself:

```
cd ~/job-search/job-application-tracker && git switch main && git pull
```

**Bugs.** If the agent finds a bug in the tracker's own code, it does not fix it. It tells you, and adds an entry
to `data/issues/tracker-issues.md` (with the date and time, what happened, how to reproduce it and a suggested
fix), which goes up to your data repository with the next sync. The code's maintainer reads that file and fixes the
code; you get the fix with the next `git pull`.

**Adaptations.** If something is new, unknown or works differently in Antigravity, the agent follows section 11b
of `AGENTS.md` (with the Antigravity notes in `GEMINI.md`): it explains the problem, waits for your yes, makes the smallest change on a branch named
`antigravity/<short-change>`, records it in [`docs/antigravity-adaptations.md`](antigravity-adaptations.md) (what changed, why,
which files, how it was tested), runs the tests and asks before it pushes that branch. It never changes `main`.

The branch goes to the code repository itself, so you need write access there (the code repository's owner adds
you as a collaborator). The agent pushes only its `antigravity/...` branch and opens a pull request; it never
pushes `main` and never merges. Without write access, the agent stops and tells you instead of pushing.

The code repository's owner reviews and merges the pull request. Until then you can keep running from the
branch: your records live in `data/`, which is a separate repository and does not change when the code branch does.

## 11. If something goes wrong

- The agent's own troubleshooting table is `docs/troubleshooting.md` (from `AGENTS.md`, section 10), with the
  Antigravity rows in `GEMINI.md`.
- To see exactly what the last sync changed: `git -C data log -p -1`.
- To undo a run that is still in progress: `python3 -m tracker sync abort data`. Finished syncs are commits and can
  be reverted with ordinary git, so nothing is ever lost.
