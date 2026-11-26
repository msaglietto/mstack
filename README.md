# mstack

mstack is my own set of skills and tools for working with AI coding agents.

It has only things I wrote. Third-party skills are installed separately.

## Skills

- `deliver`: you give a task. The agent plans, builds, verifies, crosschecks, opens a PR, watches CI, and then merges or stops when the PR is ready.
  - `/deliver <task>` goes all the way to merged.
  - `/deliver ready <task>` does the same work but never merges.
- `verify-changes`: proves that a change works. It writes a success check and gives one verdict: `VERIFIED`, `NOT VERIFIED` or `INCONCLUSIVE`. For new or fixed behaviour, the check fails before the change and passes after it. For refactors and other changes that keep behaviour, the check gives the same result before and after.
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
```

## Layout

```
skills/
  deliver/
    SKILL.md
    PR-TEMPLATE.md
    scripts/pr-wait
    scripts/tests/
  verify-changes/SKILL.md
  crosscheck/SKILL.md
scripts/
  link.sh
  check-frontmatter
  tests/
docs/design/deliver.md
README.md
```

The design of `deliver` is in [docs/design/deliver.md](docs/design/deliver.md).

## Credits

Some ideas come from these projects:

- tstack by Theo Browne
- mattpocock/skills by Matt Pocock
- addyosmani/agent-skills by Addy Osmani
- the Cursor plugins repo: pstack by Lauren Tan ("poteto") and cursor-team-kit

No text was copied from them.
