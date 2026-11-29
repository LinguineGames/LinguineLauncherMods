# Branch access: the settings to apply when the repository is made

The repository's branch access, and the GitHub settings that apply it, as GitHub names them today, for the
maintainer to apply by hand when the repository is made. Nothing here is applied by any tool. Where GitHub's options
differ, the intent below decides and this page is corrected.

## The intent

- **`main`**, by a repository ruleset: changes only through a pull request; the check must pass; one approval needed;
  approvals dismissed when new commits are pushed; conversations resolved; no force push; no deletion. The maintainer
  is the only bypass actor, because GitHub does not let an author approve their own pull request: the maintainer's own
  pull requests still run the check, and are merged by the maintainer's bypass, never pushed directly.
- **`mods-list`**, by a second ruleset: no one may create, update or delete it except the publishing workflow; no force
  push. The workflow pushes with a **deploy key** with write access kept as an Actions secret, the one bypass actor.
  The key is used only by the publishing job.
- **Workflows**: the pull request check runs with a read-only token (`permissions: contents: read`), on
  `pull_request`, never `pull_request_target`, so a fork's pull request runs no code with write access and cannot reach
  the deploy key. The publishing job runs only on `push` to `main`, and only it is given the secret. First-time
  contributors' workflow runs need the maintainer's approval.
- **Other branches**: contributors work in forks; the repository holds only `main` and `mods-list`.

The repository: **`github.com/LinguineGames/LinguineLauncherMods`**, public (GitHub Actions is free and unlimited for
public repositories on standard runners). The local folder is still named `LinguineMods`; it is renamed when the
repository is made.

## 1. The repository

- Visibility: **Public**.
- Default branch: **`main`**.
- Settings, General, Features: Issues on (an issue form for people who do not use git may come later); Wikis and
  Projects off.
- Settings, General, Pull Requests: allow merge commits or squash as the maintainer prefers; **Automatically delete
  head branches** on (contributors work in forks, so this only tidies the maintainer's own branches, which are not
  kept: the repository holds only `main` and `mods-list`).

## 2. `main`: a repository ruleset

Settings, Rules, Rulesets, **New branch ruleset**:

- Name: `main`. Enforcement status: **Active**.
- Target branches: **Include default branch** (`main`).
- Bypass list: **the maintainer only** (Repository admin role, or the maintainer's account), mode **For pull requests
  only** where offered, so the maintainer's own pull requests still run the check and are merged by the bypass, never
  pushed directly. GitHub does not let an author approve their own pull request; this is why the bypass exists.
- Rules:
  - **Restrict deletions**: on.
  - **Block force pushes**: on.
  - **Require a pull request before merging**: on, with
    - Required approvals: **1**;
    - **Dismiss stale pull request approvals when new commits are pushed**: on;
    - **Require conversation resolution before merging**: on.
  - **Require status checks to pass**: on, with the check **`check`** (the job of `.github/workflows/check.yml`;
    it appears in the list once it has run on one pull request). "Require branches to be up to date before merging":
    on, so the revision rule compares with the `main` the pull request will land on.
  - Leave "Restrict creations", "Restrict updates" (apart from the pull request rule) and "Require signed commits"
    off unless the maintainer decides otherwise.

## 3. `mods-list`: a second repository ruleset

Settings, Rules, Rulesets, **New branch ruleset**:

- Name: `mods-list`. Enforcement status: **Active**.
- Target branches: **Include by pattern** `mods-list`.
- Bypass list: **the deploy key** (Settings, Rules allows "Deploy keys" as a bypass actor) and nothing else. The
  maintainer is not on it: a bad list is rolled back by the workflow publishing a fixed `main`, or by the maintainer
  temporarily adding themselves, reverting with a new commit (never a force push), and removing themselves again.
- Rules: **Restrict creations**, **Restrict updates**, **Restrict deletions** and **Block force pushes**: all on. So
  no one but the publishing workflow (through the deploy key) may create, update or delete the branch, and no one may
  force push.

## 4. The deploy key and its secret

1. On the maintainer's machine, make a key pair for this one use, with no passphrase:
   `ssh-keygen -t ed25519 -N "" -C "LinguineLauncherMods mods-list publisher" -f mods-list-key`.
2. Settings, Deploy keys, **Add deploy key**: title `mods-list publisher`, the public half (`mods-list-key.pub`),
   **Allow write access**: on.
3. Settings, Secrets and variables, Actions, **New repository secret**: name **`MODS_LIST_DEPLOY_KEY`**, the private
   half (`mods-list-key`) as its value. Delete both files from the machine afterwards.
4. Only `.github/workflows/publish.yml`'s job reads the secret; it runs only on `push` to `main`. The pull request
   check never sees it: secrets are not given to workflows run from forks' pull requests, and it runs on
   `pull_request`, never `pull_request_target`.

## 5. Actions

Settings, Actions, General:

- Actions permissions: **Allow LinguineGames, and select non-LinguineGames, actions and reusable workflows**, with
  **Allow actions created by GitHub** on (the workflows use only `actions/checkout` and `actions/setup-python`).
- Fork pull request workflows from outside collaborators: **Require approval for first-time contributors** (or for
  all outside collaborators, if the maintainer prefers).
- Workflow permissions: **Read repository contents and packages permissions** (the default token is read-only; each
  workflow also says `permissions: contents: read`). **Allow GitHub Actions to create and approve pull requests**:
  off.

## 6. Other branches

Contributors work in forks; branch names do not matter. The repository itself holds only `main` and `mods-list`.

## Checking it afterwards

- Open a pull request from a fork with a deliberately broken `mod.json`: the `check` job fails and the merge button
  is blocked.
- Try `git push origin HEAD:mods-list` as the maintainer: refused.
- Merge a good pull request: the `publish` job runs, and `mods-list` gains one commit holding `mods-list.json.gz`,
  readable at `https://raw.githubusercontent.com/LinguineGames/LinguineLauncherMods/mods-list/mods-list.json.gz`.
