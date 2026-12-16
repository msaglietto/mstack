---
name: cleanup-to-prd
description: Scan a repo for slop, needless complexity and weak tests, check each finding against the code and its history, let the user pick which to fix, and write behaviour-preserving PRDs that deliver-prd can build.
disable-model-invocation: true
argument-hint: "[<area or focus>] | resume [slug]"
---

You look for code the repo would be better without: slop, needless complexity, dead code and weak tests. You show the user ranked candidates with evidence. For the ones the user picks, you write PRDs that `/deliver-prd` can build without asking anyone. Every requirement keeps behaviour and can be proven false.

The user is here for the whole session. Decisions are theirs. Facts about the repo are yours: look them up, never ask for them.

## Rules

- Never edit code, tests or config. The output is PRD files in `docs/prd/` and your notes.
- Never install anything into the repo. Run analysis tools only in ways that leave no trace: `npx`, `uvx`, `pipx run`, `go run <tool>@<version>`. Never touch a manifest or a lockfile.
- Never start `/deliver-prd`. The user starts it.
- Never commit, unless the user asks.
- A finding without evidence is not a finding. Evidence is `path:line` plus the command or reading that found it.
- Be honest. Say when a candidate is weak, and when a cleanup costs more than it saves. Fewer strong candidates beat a long list.
- Every choice the user makes goes through the question tool the harness provides (`AskUserQuestion` in Claude Code). Never write options as a list for the user to answer by letter. See Asking.

## Modes

- `/cleanup-to-prd`: scan the hot spots (see step 1).
- `/cleanup-to-prd <area or focus>`: scan only that. It can be a path, a module, a concept ("the payment flow"), or a category ("just the tests").
- `/cleanup-to-prd resume [<slug>]`: continue from a notes file. Without `<slug>`, list the folders under `~/.local/state/mstack/cleanups/<repo>/` and ask which one. Read `notes.md` and continue at its `Current step`.

## Files

- Notes: `~/.local/state/mstack/cleanups/<repo>/<slug>/notes.md`, from `templates/notes.md` in this skill's folder. `<repo>` is the repo's folder name. `<slug>` is a short name for this run, in lowercase with dashes. If the folder exists, pick another slug; only `resume` reuses one. Keep one `Current step:` line near the top and update it in place. Update the notes after every step, so a compaction or a new session loses nothing.
- Rejected: `~/.local/state/mstack/cleanups/<repo>/rejected.md`, shared by all runs in this repo. One line per rejected candidate: the date, the paths, the category, the reason, and the evidence it rested on.
- PRDs: `docs/prd/<name>.md`, from `templates/prd.md` in this skill's folder.

## Flow

Each step ends with a condition. Do not move on until it is true.

1. **Intake.** Read the README, `CLAUDE.md` or `AGENTS.md`, the docs, the ADRs (`docs/adr/` or what the repo uses), the glossary, the PRDs in `docs/prd/`, and `rejected.md`. Find the languages, the test runner, the build command and the CI checks. Record the base commit (`git rev-parse HEAD`).
   Pick the scope:
   - If the user named an area or focus, use it.
   - Otherwise find the hot spots: for each file, the commits that touched it in the last 200 commits (all of them if there are fewer) times its line count. Take the top of that list and the modules around it. Code that changes often is where a cleanup pays back. If no area stands out, scan the whole repo and say so.

   Write the scope and why in the notes before you scan.
   Done when the notes file exists with the base commit, the scope, and the repo facts.

2. **Evidence.** Collect findings in four categories. See Categories for the signals.
   - Run the tools that fit the repo's languages (see Tools). Record each exact command, its version and a summary of its output in the notes. A tool that is missing or fails is noted and skipped.
   - Then read the code in scope. Use read-only subagents with fresh context for wide reads, one per category or per area, in parallel. Each returns candidates with evidence. Keep only their conclusions.

   A candidate is one change with one purpose, for example "inline the `UserServiceWrapper` pass-through into its 3 callers". It has the paths and lines, the category, the signal, the evidence, and the proposed fix.
   Done when every candidate in the notes has evidence.

3. **Triage.** Try to prove each candidate wrong before you keep it. You are the only check, so be strict:
   - **Chesterton's fence.** Find why the code exists: `git log -S`, `git blame`, the PR or commit that added it. A reason that still holds kills the candidate.
   - **Hidden users.** Look for what a static tool misses: dynamic imports, string-built paths, reflection, plugin or route registries, framework conventions (files loaded by name), config, scripts, CI, other packages in the workspace, and public exports other repos may use.
   - **Deletion test.** For a module you call shallow: if you deleted it, would its complexity disappear, or reappear in every caller? Only "disappears" or "concentrates in one place" keeps it.
   - **ADRs.** Drop a candidate that goes against an ADR. Keep it only when the friction is strong, marked `contradicts ADR-NNNN` with the reason.
   - **Rejected before.** Drop a candidate that is in `rejected.md`, unless its evidence has changed. Say which ones you dropped for this reason.
   - **Worth it.** Drop a candidate whose fix costs more than it saves.

   Rate the rest:
   - `Strong`: the evidence is clear, and the fix removes code or concepts.
   - `Worth exploring`: likely, but it needs a closer look while building.
   - `Speculative`: a hunch with some evidence.

   Give each one a rough size: one PR, a few PRs, or many. Mark it `hard to undo` if the fix:
   - removes or changes a public API, CLI, file format or config key
   - touches data, a schema or a migration
   - removes a dependency other packages may use
   - deletes a feature that is unused but may be wanted

   Group candidates that share an area or a fix into themes.
   Done when every kept candidate has a rating, a size and its hard-to-undo flags, and every dropped one has its reason in the notes.

4. **Pick.** Send the ranked summary as a message, strongest first, grouped by theme. For each candidate give its name, area, category, problem, fix, evidence count, rating, size, and `hard to undo` if it applies. In one line, name the candidates you dropped in triage and why, so the user can ask for one back.
   Then ask with `multiSelect` which candidates become PRDs: at most 4 options a question, so put up to 4 questions in a call, by theme, and make more calls if needed. Each option's description gives the fix, the rating and the size.
   For each candidate the user did not pick, ask in one more call: rejected for good (with the reason as the options: not a problem, too risky, not worth it now), or just not now. Write each rejection for good in `rejected.md`. "Not now" is not written there.
   Done when the picks and the rejections are in the notes and in `rejected.md`.

5. **Decide.** Settle every decision the picks need, before you write anything. Ask in rounds with the question tool, the recommended option first, `hard to undo` in the question text when it is. Every hard-to-undo flag from step 3 needs an answer: `deliver-prd` parks any task that meets an open hard-to-undo question. Also ask about easy decisions where you can't guess well. Take your recommendation for the rest and list it under Defaults taken.
   When a question needs a fact from the repo, find it yourself. Don't hold the round for it.
   Done when no decision the PRDs need is open.

6. **Write.** Split the picks into PRDs: one per theme that can ship and be useful on its own, at most about 15 requirements each. Order them so that a PRD that deletes something comes before one that restructures what is left. Write one file per PRD at `docs/prd/<name>.md` from `templates/prd.md`. See The PRD.
   Before creating a file, write its path and id in the notes. Never overwrite an existing file. Pick another name.
   Fill every `{{fill: ...}}` slot. A section with nothing to say gets "none". Check with `grep -n '{{fill:' docs/prd/<name>.md` and fix every hit. Write the status as `draft`.
   Done when every PRD file exists with no `{{fill:` left.

7. **Approve.** Show each PRD: its path, its summary, and its requirements with their `Evidence:`, `Keep:`, `Check:` and `Decided:` lines, then its Must not touch, Defaults taken and Out of scope. Ask for approval with the question tool. Put every change the user asks for into the file now, since `deliver-prd` never edits a PRD. If a change opens a decision, go back to step 5 for it. Set the status to `approved <date>` only after a yes to the PRD as it now stands.
   Done when each PRD is approved, or the user chose to keep it `draft`.

8. **Hand off.** Give the exact command, with only approved PRDs, in build order:

   ```
   /deliver-prd docs/prd/<a>.md docs/prd/<b>.md
   ```

   Put in only PRDs not handed off before. A PRD handed off twice would be built twice. Mark each PRD in the command `handed off <date>` in the notes. Name each PRD left out and why. If the PRDs are not committed, say so: `deliver-prd` reads them from the checkout it runs in, and its task worktrees start from the remote default branch.
   Set `Current step: done` in the notes only when every PRD is approved. Otherwise leave it at `7 approve`.

## Categories

Look for these signals. They are where to look, not a checklist to fill. Judge each against how the rest of the repo is written: what is slop in one codebase is the local style in another.

**Dead code**
- files nothing reaches from an entry point
- exports nothing imports, and parameters, options and branches nothing uses
- dependencies nothing imports
- flags or config values that are always on or always off
- commented-out code, and TODO stubs that return a fixed value

**Slop**
- comments that restate the code, narrate the change ("now we..."), or talk to a reviewer
- defensive checks on values the types or callers already guarantee
- try/catch that only logs and rethrows, or swallows the error and returns a default that hides a bug
- fallbacks that mask a broken invariant (`?? {}`, `|| []` on data that is never empty)
- casts to `any` or `unknown`, `@ts-ignore`, `# type: ignore` and the like, used only to silence the type checker
- leftover debug output
- names, error handling or structure that do not match the rest of the file

**Complexity**
- shallow modules: an interface nearly as big as the code behind it, wrappers and pass-throughs, helpers used once, barrel files that only re-export
- a seam with one adapter: an interface, factory or strategy with a single implementation and no test double
- the same logic written twice or more
- one concept spread over many small files, so reading it means jumping between them
- conditionals for one special case scattered through a shared flow, and boolean parameters that switch modes
- files over 1000 lines that keep growing
- types where every field is optional, hiding the real shape

**Tests**
- tests that assert only on their own mocks, or that re-implement the code they test
- tests that reach past a module's interface into its internals, so they break on every refactor
- tests with no real assertion, skipped tests, and tests that cannot fail
- duplicate tests: the same behaviour checked several times at the same seam
- tests that cover only dead code
- big snapshots nobody reads
- a behaviour that matters with no test at the seam that would catch it breaking. Report these too: a cleanup PRD may need to add that test first, so the rest of the cleanup can prove it kept behaviour.

## Tools

Run the ones that fit, without installing them. Examples:

| Language | Dead code and dependencies | Duplication | Mutation |
|---|---|---|---|
| JS / TS | `npx knip`, `npx madge --orphans <entry>` | `npx jscpd <dir>` | `npx -p @stryker-mutator/core -p @stryker-mutator/<runner>-runner stryker run --testRunner <runner> --mutate <paths>` |
| Python | `uvx vulture <dir>`, `uvx deptry .` | `npx jscpd <dir>` | `uvx mutmut run` |
| Go | `go run golang.org/x/tools/cmd/deadcode@latest ./...` | `npx jscpd <dir>` | none known; use branch coverage |

Check each tool's current flags with `--help` before you rely on them. Git gives the hot spots in any language: `git log -n 200 --name-only --format=` counted per file. A tool's output is a lead, not a finding. Triage it like anything else.

Test requirements need a mutation run that works unattended. So in step 2, if the scope has test candidates, try the mutation tool on one small module in scope, in a temporary worktree (`git worktree add <tmp> HEAD`, removed after), so its config and output never touch the checkout. Record the exact command that worked and how long it took, or why it failed. A task can't fix a mutation setup on its own, so a tool that did not run here means coverage is the fallback (see The PRD).

## Asking

- The question tool takes at most 4 questions per call and 2 to 4 options per question. The user can always type their own answer.
- Context that doesn't fit in a question or its option descriptions (the ranked summary, a PRD) goes in a message just before the call. In T3 Code, mid-turn, send it with `send_to_user`.
- Without a question tool (for example Codex outside Plan mode), ask in plain text instead: number each question, and give your recommended answer worded so "yes" takes it.

## The PRD

The reader is `deliver-prd` and its task sessions. `deliver-prd` splits each PRD into tasks, gives each task an excerpt of the requirements it covers, and runs `deliver` on it unattended. So each requirement must make sense on its own, and nothing may be left for the session to ask.

A task session sees only its requirements, never the rest of the PRD. So everything a task needs sits inside the requirement: its paths, its evidence, what it must leave alone, its check and its decisions. The PRD-level sections (Evidence, Must not touch, Decisions) are for the user and for `deliver-prd`'s planning.

- **Id.** 2 to 4 capital letters, unique among the PRDs in `docs/prd/`. Requirements are `<Id>-R1`, `<Id>-R2`, ... in one sequence. Never renumber or reuse an id once the PRD is approved.
- **One claim each.** Each requirement is one change someone can observe, written as a claim that can be false. For example: "`src/legacy/export.ts` and its test no longer exist, and nothing imports them." A requirement must change code: there is no requirement that only reports.
- **Paths, and their evidence.** Unlike a feature PRD, a cleanup names exact paths, and line numbers where they help. Paths go stale: `deliver-prd` runs tasks one at a time, each on a newer base. So each requirement has an `Evidence:` line with the command or reading that found it and what it showed at the base commit. The task reruns it first, on its own base. If it no longer shows the same thing, the task builds nothing for that requirement and ends `blocked`, with the rerun output. It never widens scope to make up for it. Only the user decides what a stale requirement becomes.
- **Keep lines.** Each requirement has a `Keep:` line naming what it must leave alone: public interfaces the user chose to keep, files with hidden users found in triage, and code an ADR protects. Write `Keep: none` when nothing applies.
- **Checks keep behaviour.** Each `Check:` line is in the form `deliver` uses for a success check: what is checked, how, the threshold, and where. `deliver` hands it to `verify-changes` as a "keeps behaviour" change: same result before and after, from a command that exercises the touched code, or the verdict is `INCONCLUSIVE`. So a check has two parts:
  - The change happened: a grep, an import graph, a tool's output, or a line count, with its threshold.
  - Behaviour stayed: a named command gives the same result before and after, and it exercises the touched code. Pick it by the change:
    - Restructure, inline, merge duplicates, remove slop: the tests at the seam that covers the code (name it), plus typecheck where the repo has one. Add a CLI run or a request where tests are thin. The command must not consist only of tests the requirement removes.
    - Delete dead code: no test runs dead code, so the proof is that the code was dead and nothing changed. Before: the evidence command lists the paths as unused, and the build, typecheck and full test suite pass. After: the paths are gone, the build, typecheck and suite give the same result, and the evidence command reports nothing new as unused. Add the build output size within a stated tolerance where the repo builds a bundle.

  If no test covers a behaviour a restructure touches, add a requirement before it that writes that test at the highest seam the repo has and passes on the current code. That one is an "adds behaviour" check: the test exists after and not before.
- **Test cleanups prove coverage stays.** A requirement that removes, merges or rewrites tests has a `Covered by:` line: for each affected test, the behaviour it covered and the test that still covers it, or "only removed code". Its `Check:` adds a mutation run on the touched modules, with a score that does not drop, using the exact command that worked in step 2. If no mutation tool ran in this repo, branch coverage on the touched modules must not drop instead. Say which one in a `Decided:` line. Mutation output stays out of the commit.
- **Decided lines.** Under each requirement, one `Decided:` line per settled decision it rests on, from step 5, including defaults taken. Without it, a task session would park on a hard question that is already settled, or quietly decide an easy one the other way.
- **Out of scope.** Each item with a reason, including the candidates from the same theme the user did not pick.

## Done

- The PRDs are in `docs/prd/`, approved or knowingly `draft`, with no `{{fill:` left.
- Every requirement stands alone: its paths, an `Evidence:` line, a `Keep:` line, a `Check:` that proves the change and the kept behaviour, and a `Decided:` line for each decision it rests on. No hard-to-undo question is open in an approved PRD.
- The rejections for good are in `rejected.md`.
- The user has the `/deliver-prd` command with only the ready PRDs, or knows why there is none.
- The notes say `Current step: done`, or `7 approve` while a PRD is still `draft`.
