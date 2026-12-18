# Design: cleanup-to-prd

Status: built, untested. Where this document and the skill differ, the skill wins.

## Goal

I point the agent at a repo, or one area of it. It finds the slop, the needless complexity, the dead code and the weak tests, and it shows me ranked candidates with evidence. I pick the ones worth fixing. It writes PRDs that `/deliver-prd` can build unattended. Every requirement keeps behaviour and can be proven false.

## Why

Agent-written code piles up slop: comments that restate the code, defensive checks on trusted paths, casts that silence the type checker, pass-through wrappers, duplicated helpers, dead files, and tests that assert on their own mocks. The tools I had stop short:

- `/simplify` and deslop review a diff, not the codebase.
- `improve-codebase-architecture` (mattpocock/skills) scans the codebase and has good vocabulary: deep and shallow modules, seams, the deletion test. But its candidates rest on one read-through, and it ends in a conversation, not in work anything can build.
- A cleanup that deletes tests can pass any check trivially, so it needs stricter proof than a feature.

## What it does differently

- **Evidence, not impressions.** Each finding has `path:line` and the command or reading that found it. Where they fit, analysis tools run without being installed (`npx`, `uvx`, `pipx run`, `go run`): knip, madge, vulture, deptry, deadcode, jscpd. Their output is a lead that gets triaged like anything else.
- **Scope by churn.** Without a named area, the scan starts where the code changes most (commits times size over the last 200 commits), since a cleanup pays back where people keep working.
- **Triage that tries to kill each candidate.** Chesterton's fence (`git log -S`, blame), hidden users (dynamic imports, registries, framework conventions, public exports), the deletion test, ADRs, and earlier rejections. There is no second-model verifier pass; I chose not to have one.
- **Memory of rejections.** A candidate I reject for good, with its reason, goes in `~/.local/state/mstack/cleanups/<repo>/rejected.md`. It is not suggested again unless its evidence changes.
- **Output for `deliver-prd`.** The PRDs follow `idea-to-prd`'s format (`Id:`, `<Id>-R<n>`, `Check:`, `Decided:`), plus Evidence and Must not touch sections. Hard-to-undo questions are asked before writing, so `deliver-prd` tasks don't park on them.

## Pieces

| Piece | What it does |
|---|---|
| `skills/cleanup-to-prd/SKILL.md` | New, user-invoked: `/cleanup-to-prd [<area or focus>]` and `/cleanup-to-prd resume [slug]`. |
| `skills/cleanup-to-prd/templates/prd.md` | The cleanup PRD shape. |
| `skills/cleanup-to-prd/templates/notes.md` | The session notes, so a long session survives a compaction. |
| `skills/cleanup-to-prd/scripts/keys.mjs` | Turns a Stryker report or a JSON coverage file into keys made of source text, not line numbers, and diffs two of them. Test-cleanup checks cite it, so no run writes its own comparison script into a place that gets cleaned up. |
| `deliver-prd`, `deliver`, `verify-changes` | Unchanged. They build the PRDs. |

## Flow

1. **Intake.** Read the docs, ADRs, glossary, existing PRDs and `rejected.md`. Record the base commit. Pick the scope: the area I named, or the hot spots.
2. **Evidence.** Run the tools that fit, then read the code with read-only subagents, one per category or area. Four categories: dead code, slop, complexity, tests.
3. **Triage.** Try to prove each candidate wrong. Rate the rest `Strong`, `Worth exploring` or `Speculative`, size them, flag the hard-to-undo ones, and group them into themes.
4. **Pick.** A ranked summary message, then `multiSelect` questions by theme. For each candidate I don't pick: rejected for good (with a reason) or not now.
5. **Decide.** Question rounds until no decision the PRDs need is open. Every hard-to-undo flag gets an answer.
6. **Write.** One PRD per theme that ships on its own, at most about 15 requirements. Deletions come before restructuring.
7. **Approve.** I approve each PRD with the question tool. Changes go in now, since `deliver-prd` never edits a PRD.
8. **Hand off.** The exact `/deliver-prd` command with the approved PRDs in build order. The skill never starts it. If the PRDs aren't on the remote default branch, it asks whether to commit them on a branch and open a PR, since `deliver-prd` builds from that branch. The notes folder ends with only `notes.md`.

## The PRD rules that matter for `deliver-prd`

- **Each requirement stands alone.** A `deliver-prd` task sees only the excerpt for its requirements. So each requirement carries its own `Evidence:`, `Keep:`, `Needs:` and `Decided:` lines, not just the PRD-level sections.
- **Evidence is rerun per task.** Tasks run one at a time, each on a newer base, so paths go stale. Every requirement has a fixed `Before building:` line, copied word for word, because a filled placeholder would lose the rule. The task reruns the evidence and compares paths and symbols, not line numbers. If they no longer hold, it builds nothing and ends `Result: park`. That lands in `deliver-prd`'s needs-your-call list, so my answer brings the task back (a `blocked` task has no way back), and `deliver-prd` may not drop a requirement on its own.
- **Checks can reach `VERIFIED`.** Two parts: the change happened (a grep, an import graph, a count), and behaviour stayed. Behaviour stayed means a named command that exercises the touched code gives the same pass or fail for every remaining test, with removed tests named. Otherwise `verify-changes` says `INCONCLUSIVE` or `NOT VERIFIED`. Three cases get their own form:
  - **Dead-code deletion:** no test runs dead code, so the commands that read it are the typecheck or lint over its files and the pinned evidence tool. Triage applies the deletion in the scratch clone to find what else becomes unused, so the check doesn't trip on that cascade.
  - **UI paths:** they use the project verify skill and before and after screenshots.
  - **A guard test added before a restructure:** it passes on the current code, so it can't be an "adds behaviour" check. It is "keeps behaviour", plus a named one-line break that makes it fail, and the restructure `Needs:` it.
- **Test cleanups prove coverage stays.** Each removed, merged or rewritten test names the behaviour it covered and the test that still covers it. Unless the tests covered only removed code, the check adds a mutation run on the modules that remain: no mutant killed before survives after. During the scan the skill runs that exact command in the scratch clone, with dependencies installed there, and writes it into the PRD, since an unattended task can't set the tool up. When it doesn't run, or one run takes more than about 20 minutes, branch coverage is the fallback: no branch covered before may be uncovered after. Trials start with the smallest module and are stopped at 20 minutes, since the first real run waited 46 minutes on a module that was never going to fit. Both comparisons use `keys.mjs`, matched by source text, so a moved line still matches and a gone key must sit in removed code.
- **Base is the remote default branch.** `deliver-prd` builds every task from `origin/<default>`, so the scan reads that commit, not my local checkout. Code only on a local branch is out of scope until it merges.
- **Prerequisites are separate tasks.** A `Needs:` line says the prerequisite is built and merged in an earlier task, because `deliver` takes its "before" result on unchanged code. A stale-evidence park offers drop, or a rescope with a revised claim and check written out, since `deliver-prd` keeps an approved check fixed unless I accept a new one.
- **Scratch clone.** Every analysis tool and experiment runs in a clone at the base commit under the notes folder, because tools like jscpd and Stryker write reports and caches. It is a clone, not a worktree, so dependency installs (with lifecycle scripts off) can't touch the user's git config or hooks. The user's checkout only ever gains files in `docs/prd/`. The clone, tool folders, reports and logs are deleted at the end.
- **Behaviour changes are explicit.** Removing a swallow-and-default catch, a masking fallback or a supported option changes behaviour. Triage either proves the path unreachable, or flags it. I accept or drop each flag, and an accepted one gets a fails-before, passes-after check.
- **Dependent evidence.** A requirement with a `Needs:` line records the evidence expected after its prerequisites, found by applying them in the scratch clone. Its `Before building:` line compares against that, or against my rescoping answer when the task comes back from a park.
- **Decided lines.** Each requirement carries the decisions it rests on, so an unattended task neither parks on a settled hard question nor decides an easy one the other way.

## Not doing

- Applying fixes. `deliver-prd` does that.
- An HTML report. A chat summary plus `multiSelect` fits the question-tool rule and needs no extra file.
- A cross-model verifier of findings. Maybe later, if false positives show up in real runs.
- Running in CI or on a schedule.
