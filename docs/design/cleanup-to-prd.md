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
| `deliver-prd`, `deliver`, `verify-changes` | Unchanged. They build the PRDs. |

## Flow

1. **Intake.** Read the docs, ADRs, glossary, existing PRDs and `rejected.md`. Record the base commit. Pick the scope: the area I named, or the hot spots.
2. **Evidence.** Run the tools that fit, then read the code with read-only subagents, one per category or area. Four categories: dead code, slop, complexity, tests.
3. **Triage.** Try to prove each candidate wrong. Rate the rest `Strong`, `Worth exploring` or `Speculative`, size them, flag the hard-to-undo ones, and group them into themes.
4. **Pick.** A ranked summary message, then `multiSelect` questions by theme. For each candidate I don't pick: rejected for good (with a reason) or not now.
5. **Decide.** Question rounds until no decision the PRDs need is open. Every hard-to-undo flag gets an answer.
6. **Write.** One PRD per theme that ships on its own, at most about 15 requirements. Deletions come before restructuring.
7. **Approve.** I approve each PRD with the question tool. Changes go in now, since `deliver-prd` never edits a PRD.
8. **Hand off.** The exact `/deliver-prd` command with the approved PRDs in build order. The skill never starts it and never commits.

## The PRD rules that matter for `deliver-prd`

- **Each requirement stands alone.** A `deliver-prd` task sees only the excerpt for its requirements. So each requirement carries its own `Evidence:` and `Keep:` lines, not just the PRD-level sections.
- **Evidence is rerun per task.** Tasks run one at a time, each on a newer base, so paths go stale. Each task reruns its requirement's evidence first. If it no longer holds, the task builds nothing and ends `blocked` with the rerun output. Only I decide what a stale requirement becomes, since `deliver-prd` may not drop a requirement on its own.
- **Checks have two parts.** The change happened (a grep, an import graph, a count), and behaviour stayed: a named command that exercises the touched code gives the same result before and after, which is `verify-changes`' "keeps behaviour" form. Otherwise the verdict is `INCONCLUSIVE`. The behaviour command must not be only the tests being removed. Deleting dead code is the special case, because no test runs dead code: the evidence tool shows the paths unused before, and the build, typecheck and suite give the same result after. If nothing covers a behaviour a restructure touches, an earlier requirement adds that test first.
- **Test cleanups prove coverage stays.** Each removed, merged or rewritten test names the behaviour it covered and the test that still covers it. The check adds a mutation run on the touched modules that must not drop. The skill tries the mutation tool on one module during the scan, in a temporary worktree, and writes the exact command into the PRD, since an unattended task can't set the tool up. When it doesn't run, branch coverage is the fallback.
- **Decided lines.** Each requirement carries the decisions it rests on, so an unattended task neither parks on a settled hard question nor decides an easy one the other way.

## Not doing

- Applying fixes. `deliver-prd` does that.
- An HTML report. A chat summary plus `multiSelect` fits the question-tool rule and needs no extra file.
- A cross-model verifier of findings. Maybe later, if false positives show up in real runs.
- Running in CI or on a schedule.
