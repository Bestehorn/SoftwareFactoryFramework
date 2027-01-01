# Adopting an existing installation into the installer's lock

A project set up before the framework shipped its installer holds the framework's files but no
`config/framework-lock.json`. Without that lock the installer's `plan` and `apply` refuse the
project, and every update inventories the framework's files by hand. The installer's `adopt` verb
writes the lock for such a project from what its files already hold, and changes none of them.

Adoption is two pull requests, done once per project:

- **PR A** runs `adopt` and commits the lock it writes, in a pull request of its own.
- **PR B** is the project's next ordinary update, which runs from that lock.

Nothing here is specific to one project. The names you fill in are written as placeholders:

| Placeholder | Is |
|---|---|
| `<framework>` | the local clone of the framework repository |
| `<tag>` | the release the adoption targets, a `vYYYY.MM.DD[.N]` tag |
| `<staging>` | the directory that release is exported into |
| `<YYYYMMDD>` | the date in the name of an update branch |

---

## 1. When to adopt

Adopt a project that holds framework files and no `config/framework-lock.json`, at a release that
ships the installer's layout: the export holds
`<staging>/src/payload/scripts/framework_installer/layout.json`. A project that already has a lock
is not adopted; it updates with `plan` and `apply`, and `adopt` refuses it. A release that ships no
layout cannot be the target; `adopt` refuses it too.

Adopt one project at a time, through both of its pull requests.

## 2. Preconditions

### Step 0a: move the project's framework fixes into the framework

`adopt` records a file that differs from every framework version as the project's own, the class
`project`, and no update touches that file again. Before adopting, the operator moves each local
fix that belongs in the framework into the framework, so that a release carries it and the
project's file is the framework's again. A local change that is the project's own stays where it
is.

### The old settings files are migrated first

`adopt` refuses a project that still holds an old settings file while `config/framework.json`
does not exist. On the update branch of PR A (section 3), before `adopt` runs:

- Copy the main checkout's gitignored GitLab settings file, where there is one, into the worktree
  with one shell `cp`, as `prompts/update.txt` step 5 copies it. A linked worktree holds only
  tracked files, so without the copy the migration loses that file's settings, and the copy by
  `cp` keeps the token it holds out of the session.
- From the worktree's root, run `python scripts/framework_settings.py migrate`, or
  `python <staging>/src/payload/scripts/framework_settings.py migrate` where the project holds no
  `scripts/framework_settings.py`. With no old file it prints `nothing to migrate`.
- Commit what the migration changed, and no gitignored file.

`adopt` runs only on a clean working tree, so the migration is committed before it runs.

## 3. PR A: adopt and commit the lock

- Pin the framework's newest release as `<tag>` and export it into `<staging>`, as
  `prompts/update.txt` step 1 does.
- Fetch, and work in a git worktree on a new branch `framework-update-<YYYYMMDD>` based on the
  remote default branch, as that prompt's step 3 does.
- Migrate the old settings files and commit the migration (section 2).
- From the worktree's root, run the export's installer:

```
python <staging>/src/payload/scripts/framework_install.py adopt --release <tag> --source <framework>
```

- Read every line it prints (below).
- Commit `config/framework-lock.json`, `config/framework-lock.sha256` and `config/framework.json`,
  and no gitignored file. Open the pull request, and merge it when CI is green.

`--source` names the framework repository, a URL or a directory; here it is the clone
`<framework>`. Without `--source`, `adopt` reads the setting `update.source_url`. The installer
never prints or logs the source.

### What adopt writes

`adopt` writes `config/framework-lock.json` and `config/framework-lock.sha256` for the release
`<tag>`, and `config/framework.json` where one of the two settings below is unset. It changes no
framework file and no marker, commits nothing and moves no ref.

- `update.source_url` unset: it records the source, for a directory the URL of that clone's
  `origin` with its user information removed, and prints `update.source_url recorded`.
- `update.mode` unset: it records `ask` and prints `update.mode recorded`.
- A value the project's settings already set is kept, and nothing is printed for it.

### What adopt prints

After the settings lines, one line for each path the release installs, sorted by path: a word, a
TAB and the path.

| Word | The project's file | What the lock records |
|---|---|---|
| `managed` | equals the release's file; where its layout row names the class `merged`, the word is `merged`, with no base | that class, at the release |
| `merged` | equals an earlier framework version, its base, named after a second TAB: the newest release tag that holds the content, else the marker (`.claude/FRAMEWORK_COMMIT`, `.kiro/FRAMEWORK_COMMIT`) whose commit holds it | `merged`, with that base, which PR B merges against |
| `seeded` | a file the release seeds, whatever it holds | `seeded`; the project's copy is kept |
| `tolerant` | a file of a `tolerant` row (the Kiro agent descriptors); `left to merge` follows after a TAB when it differs from the release's | `tolerant`; a differing one is left to the update run's merge |
| `project` | differs from every framework version | `project`, which no update touches |
| `absent` | there is no file | nothing; PR B adds the file |

Then one line for each proposed overlay: `overlay`, a TAB, the path, a TAB and a JSON object, a
line replacement that two or more `project` files share and whose text the release's file at that
path holds. A proposal is printed for review; `adopt` records no overlay.

No line names the source, a commit, or a URL read from the settings or the framework clone; an
overlay line quotes the project's file text, escaped as JSON. Results go to standard output, reasons
to standard error.

### When adopt stops

- Exit status `0`: the lock is written.
- Exit status `22`, refused: `adopt` writes nothing and names its reason: a `<tag>` that is not a
  release tag; an existing `config/framework-lock.json`; neither `.claude/` nor `.kiro/` at the
  project root; an old settings file while `config/framework.json` does not exist (migrate first);
  no source, or a source URL the installer refuses; a current directory that is not the project's
  top level; a branch other than `framework-update-<tag>`, `framework-update-<YYYYMMDD>` or
  `framework-update-<YYYYMMDD>-<N>`, a detached HEAD, or a working tree that is not clean; a tag
  the source does not hold or that its `main` does not contain; a release that ships no layout; a
  marker whose first field names no commit that `<tag>` contains (correct the marker or remove it,
  then run `adopt` again).
- Exit status `1`, error: a failure of git, or of reading or writing the settings, named with its
  reason. A failure after the first write also lists each file written before it.
- Exit status `2`, usage: `adopt` takes `--release` and `--source` only.

To run `adopt` again before the commit, first discard what it wrote: the files its error lists,
or, after a run that finished, the two lock files and its change to `config/framework.json`
(`git restore` where that file is tracked, deletion where `adopt` created it). A re-run beside
them is refused.

## 4. PR B: the next update, from the lock

PR B is the next update by `prompts/update.txt`, run after PR A merged. It runs from the lock:
step 4's `plan` and step 5's `apply` name each path the lock records, and step 7 writes the marker.
Where the project holds no `scripts/framework_install.py`, each `framework_install.py` command of
steps 4 and 5 runs as `python <staging>/src/payload/scripts/framework_install.py` from the
worktree's root, as step 4 says. The lock `apply` writes holds no base, so every later update is an
ordinary one.

## 5. What PR B does

- An adopted file unchanged since PR A is replaced with the release's file (`replace`).
- One edited since PR A is merged against its base (`merge`), or left as it was and printed as
  `conflict`, which the update run merges.
- A path PR A printed `absent` is added (`add`).
- A `project` file is never touched.

## 6. Undo

Before PR B merged, revert PR A's merge. That removes the lock and the settings PR A recorded.

After PR B merged, undo PR B first, then PR A:

- Where PR B's release orders after PR A's, run
  `python scripts/framework_install.py rollback --merge <PR B's merge>` on a
  `framework-update-<YYYYMMDD>` branch with a clean working tree: in one commit it reverts the
  merge and writes PR A's lock, which then holds PR B's release.
- Where both are one release, the usual case when no release was tagged between PR A and PR B,
  `rollback` refuses the merge: undo it with `git revert -m 1 <PR B's merge>` on a
  `framework-update-<YYYYMMDD>` branch.

Then revert PR A's merge. Where git reports a conflict on `config/framework-lock.json`, resolve it
by deleting the file (`git rm config/framework-lock.json`), then continue the revert.
