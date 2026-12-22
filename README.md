# mstack -  My Stack

mstack is my own set of skills and tools for working with AI coding agents.

It has only things I wrote. Third-party skills are installed separately. It only holds skills that apply across projects. Anything tied to one project lives in that project's repo.

## Skills

- `idea-to-prd`: you give a rough feature idea. The agent brainstorms options with you, questions you in rounds until every decision is settled, and writes PRDs in `docs/prd/` that `deliver-prd` can build.
  - `/idea-to-prd <idea>` runs the whole session and ends with the `/deliver-prd` command to run.
  - `/idea-to-prd resume [slug]` continues a stopped session.
- `cleanup-to-prd`: scans a repo, or one area of it, for slop, needless complexity, dead code and weak tests. Each finding has evidence and is triaged against the code's history. You pick which to fix, and it writes behaviour-preserving PRDs in `docs/prd/` that `deliver-prd` can build.
  - `/cleanup-to-prd [area or focus]` runs the whole session and ends with the `/deliver-prd` command to run.
  - `/cleanup-to-prd resume [slug]` continues a stopped session.
- `deliver`: you give a task. The agent plans, builds, verifies, crosschecks, opens a PR, watches CI, and then merges or stops when the PR is ready.
  - `/deliver <task>` goes all the way to merged.
  - `/deliver ready <task>` does the same work but never merges.
- `deliver-prd`: you give one or more PRDs. The agent plans them into tasks with you once, then runs each task through `deliver`, unattended.
  - `/deliver-prd <prd files...>` plans, then runs.
  - `/deliver-prd resume [run]` continues a stopped run.
- `verify-changes`: proves that a change works. It writes a success check and gives one verdict: `VERIFIED`, `NOT VERIFIED` or `INCONCLUSIVE`. For new or fixed behaviour, the check fails before the change and passes after it. For refactors and other changes that keep behaviour, the check gives the same result before and after.
- `create-verify-skill`: writes a `verify-<app>` skill into a project, one per runnable app. It says how to start, check, drive and stop the app, and keeps a map of its features and entry points. `verify-changes` uses it, and adds what each run learns. Run `/create-verify-skill` again to refresh it.
- `crosscheck`: reviewers on other models check a diff, in a limited number of rounds.
- `pr-wait`: a script inside `deliver` (`skills/deliver/scripts/pr-wait`). It waits for PR events such as checks, comments and merge state, and prints one line per event.

## Install

Link the skills into `~/.claude/skills` and `~/.agents/skills`:

```
scripts/link.sh
scripts/link.sh --dry-run   # show what would happen, change nothing
scripts/link.sh --unlink    # remove only links that point into this repo
```

The script never overwrites something that already exists. It prints a `skip` line and exits with 1 at the end.

## Checks and tests

Check the frontmatter of every skill:

```
scripts/check-frontmatter
```

Run the tests:

```
python3 -m unittest discover -s scripts/tests
python3 -m unittest discover -s skills/deliver/scripts/tests
python3 -m unittest discover -s skills/cleanup-to-prd/scripts/tests
```

## Layout

```
skills/
  idea-to-prd/
    SKILL.md
    templates/
  cleanup-to-prd/
    SKILL.md
    templates/
    scripts/keys.mjs
    scripts/tests/
  deliver/
    SKILL.md
    PR-TEMPLATE.md
    scripts/pr-wait
    scripts/tests/
  deliver-prd/
    SKILL.md
    templates/
  verify-changes/SKILL.md
  create-verify-skill/
    SKILL.md
    templates/
  crosscheck/SKILL.md
scripts/
  link.sh
  check-frontmatter
  tests/
docs/design/deliver.md
docs/design/deliver-prd.md
docs/design/create-verify-skill.md
docs/design/idea-to-prd.md
docs/design/cleanup-to-prd.md
README.md
```

The design of `deliver` is in [docs/design/deliver.md](docs/design/deliver.md).
The design of `deliver-prd` is in [docs/design/deliver-prd.md](docs/design/deliver-prd.md).
The design of `create-verify-skill` is in [docs/design/create-verify-skill.md](docs/design/create-verify-skill.md).
The design of `idea-to-prd` is in [docs/design/idea-to-prd.md](docs/design/idea-to-prd.md).
The design of `cleanup-to-prd` is in [docs/design/cleanup-to-prd.md](docs/design/cleanup-to-prd.md).

## Credits

Some ideas come from these projects:

- tstack by Theo Browne
- mattpocock/skills by Matt Pocock
- addyosmani/agent-skills by Addy Osmani
- phuryn/pm-skills by Paweł Huryn
- the Cursor plugins repo: pstack by Lauren Tan ("poteto") and cursor-team-kit

No text was copied from them.
