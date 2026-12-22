---
name: cleanup-to-prd
description: Scan a repo for slop, needless complexity and weak tests, check each finding against the code and its history, let the user pick which to fix, and write behaviour-preserving PRDs that deliver-prd can build.
disable-model-invocation: true
argument-hint: "[<area or focus>] | resume [slug]"
---

You look for code the repo would be better without: slop, needless complexity, dead code and weak tests. You show the user ranked candidates with evidence. For the ones the user picks, you write PRDs that `/deliver-prd` can build without asking anyone. Every requirement keeps behaviour, unless the user chose a behaviour change, and every requirement can be proven false.

The user is here for the whole session. Decisions are theirs. Facts about the repo are yours: look them up, never ask for them.

## Rules

- Never edit code, tests or config in the user's checkout. The output is PRD files in `docs/prd/` and your notes. Git operations on the user's repo happen only in step 8, after the user says yes. Experiments happen only in the scratch clone (see step 2).
- Never install anything into the repo. Run analysis tools only in ways that leave no trace: `npx`, `uvx`, `pipx run`, `go run <tool>@<version>`. Never touch a manifest or a lockfile.
- Never start `/deliver-prd`. The user starts it.
- Never commit, except the PRD files when the user says yes in step 8.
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
- Comparison script: `scripts/keys.mjs` in this skill's folder. Checks that compare mutation or coverage runs use it, cited by the absolute path this skill's folder has on this machine (for example `~/.claude/skills/cleanup-to-prd/scripts/keys.mjs`). Never write a comparison script of your own for a run, and never copy one into the notes folder or the repo: a Check that points at a file only this run made breaks when that file goes.
- Everything else you make (the scratch clone, tool folders, reports, logs, saved pages) is temporary. When the run ends or stops, the notes folder holds only `notes.md`.

## Flow

Each step ends with a condition. Do not move on until it is true.

1. **Intake.** Read the README, `CLAUDE.md` or `AGENTS.md`, the docs, the ADRs (`docs/adr/` or what the repo uses), the glossary, the PRDs in `docs/prd/`, and `rejected.md`. Find the languages, the test runner, the build command and the CI checks. Look for project verify skills (`.claude/skills/verify-*/` or `.agents/skills/verify-*/`): they say how the app is checked and which paths count as UI.
   Record the base commit. `deliver-prd` builds every task from the remote default branch, so scan that: `git fetch`, then `git rev-parse origin/<default>`. If the user's checkout is on another branch or has unpushed commits, say so: code that exists only there is out of scope until it merges.
   Pick the scope:
   - If the user named an area or focus, use it.
   - Otherwise find the hot spots: for each file, the commits that touched it in the last 200 commits (all of them if there are fewer) times its line count. Take the top of that list and the modules around it. Code that changes often is where a cleanup pays back. If no area stands out, scan the whole repo and say so.

   Write the scope and why in the notes before you scan.
   Done when the notes file exists with the base commit, the scope, and the repo facts.

2. **Evidence.** Collect findings in four categories. See Categories for the signals.
   - Make a scratch clone at the base commit, outside the repo, with hooks off: `git -c core.hooksPath=/dev/null clone --quiet --no-hardlinks --no-checkout <repo> <notes folder>/scratch`, then `git -C <notes folder>/scratch -c core.hooksPath=/dev/null checkout --quiet --detach <base commit>`, and set `git -C <notes folder>/scratch config core.hooksPath /dev/null` for later commands. A clone, not a worktree, so nothing in it can write to the user's `.git` (config, hooks, worktree list). Run every tool there, never in the user's checkout, because tools write reports and caches. You may install the project's dependencies in the clone, with lifecycle scripts off (`npm ci --ignore-scripts`, `pnpm install --frozen-lockfile --ignore-scripts`, `uv sync --frozen`). Never run hook installers. Reset it between experiments with `git reset --hard <base commit> && git clean -fd` (no `-x`, so installed dependencies stay). Delete it, with the tool folders, reports and logs, when the run ends or stops, and make it again if a later step needs it.
   - Run the tools that fit the repo's languages (see Tools), with pinned versions (`npx knip@<version>`), so a task gets the same output later. Record each exact command and a summary of its output in the notes. A tool that is missing or fails is noted and skipped.
   - Then read the code in scope, in the scratch clone, not the user's checkout. Use read-only subagents with fresh context for wide reads, one per category or per area, in parallel. Each returns candidates with evidence. Keep only their conclusions.

   A candidate is one change with one purpose, for example "inline the `UserServiceWrapper` pass-through into its 3 callers". It has the paths and lines, the category, the signal, the evidence, and the proposed fix.
   Done when every candidate in the notes has evidence.

3. **Triage.** Try to prove each candidate wrong before you keep it. You are the only check, so be strict:
   - **Chesterton's fence.** Find why the code exists: `git log -S`, `git blame`, the PR or commit that added it. A reason that still holds kills the candidate.
   - **Hidden users.** Look for what a static tool misses: dynamic imports, string-built paths, reflection, plugin or route registries, framework conventions (files loaded by name), config, scripts, CI, other packages in the workspace, and public exports other repos may use.
   - **Deletion test.** For a module you call shallow: if you deleted it, would its complexity disappear, or reappear in every caller? Only "disappears" or "concentrates in one place" keeps it.
   - **ADRs.** Drop a candidate that goes against an ADR. Keep it only when the friction is strong, marked `contradicts ADR-NNNN` with the reason.
   - **Rejected before.** Drop a candidate that is in `rejected.md`, unless its evidence has changed. Say which ones you dropped for this reason.
   - **Worth it.** Drop a candidate whose fix costs more than it saves.
   - **Cascade.** For a deletion, apply it in the scratch clone and rerun the evidence tool. Anything newly unused (an export only the deleted code used, a dependency) joins the candidate, or goes on its `Keep:` line with the reason. Reset the clone after.
   - **Behaviour.** Some cleanups change behaviour: removing a catch that swallows an error, a fallback that masks a broken invariant, or a supported but unused option. Either prove the path can't be reached (the types, or every caller cited in the evidence), and the candidate keeps behaviour, or mark it `changes behaviour`. Step 5 asks the user about each one.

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
   Done when every kept candidate has a rating, a size and its `hard to undo` and `changes behaviour` flags, and every dropped one has its reason in the notes.

4. **Pick.** Send the ranked summary as a message, strongest first, grouped by theme. For each candidate give its name, area, category, problem, fix, evidence count, rating, size, and the `hard to undo` and `changes behaviour` flags that apply. In one line, name the candidates you dropped in triage and why, so the user can ask for one back.
   Then ask with `multiSelect` which candidates become PRDs, one question per theme, and as many calls as needed within the tool's limits (see Asking). Each option's description gives the fix, the rating and the size. Every question needs 2 to 4 options: merge themes with one candidate into a shared question, and split a theme with more than 4 candidates into questions of 2 to 4. If only one candidate is left in all, ask yes or no instead.
   For each candidate the user did not pick, ask why, in as many calls as needed: not a problem, too risky, not worth it, or not now. The first three are rejections for good: write each in `rejected.md`. "Not now" is not written there.
   Done when every candidate's outcome (picked, rejected for good, or not now) is in the notes, and the rejections for good are in `rejected.md`.

5. **Decide.** First firm up each picked candidate rated `Worth exploring` or `Speculative`: read further and try it in the scratch clone (reset after each try) until it is `Strong`, or tell the user it did not hold and ask whether to drop it. A PRD requirement must not rest on a hunch, since `deliver-prd` can't drop it unattended.
   Then settle every decision the picks need, before you write anything. Ask in rounds with the question tool, the recommended option first, `hard to undo` in the question text when it is. Every hard-to-undo flag from step 3 needs an answer: `deliver-prd` parks any task that meets an open hard-to-undo question. So does every `changes behaviour` flag: the user accepts the change, or the candidate is dropped. Also ask about easy decisions where you can't guess well. Take your recommendation for the rest and list it under Defaults taken.
   When a question needs a fact from the repo, find it yourself. Don't hold the round for it.
   Done when every pick is `Strong` or dropped, and no decision the PRDs need is open.

6. **Write.** Split the picks into PRDs: one per theme that can ship and be useful on its own, at most about 15 requirements each. Order them so that a PRD that deletes something comes before one that restructures what is left. Write one file per PRD at `docs/prd/<name>.md` from `templates/prd.md`. See The PRD.
   Before creating a file, write its path and id in the notes. A file the notes already list belongs to this run: on resume, check it and finish it, don't make a second one. Never rewrite a PRD the notes mark `handed off`. Any other existing file: pick another name.
   Fill every `{{fill: ...}}` slot. A section with nothing to say gets "none". Check with `grep -n '{{fill:' docs/prd/<name>.md` and fix every hit. Write the status as `draft`.
   Done when every PRD file exists with no `{{fill:` left.

7. **Approve.** Show each PRD: its path, its summary, and its requirements with their `Evidence:`, `Keep:`, `Needs:`, `Covered by:`, `Check:` and `Decided:` lines, then its Must not touch, Defaults taken, Out of scope and Open questions. Ask for approval with the question tool. Put every change the user asks for into the file now, since `deliver-prd` never edits a PRD. If a change opens a decision, go back to step 5 for it. A changed decision goes into every PRD it shapes, and each other PRD it changes goes back to `draft` for approval again. Never edit a PRD the notes mark `handed off`: if a change touches one, let the user choose between dropping the change and putting it in a new PRD that builds after it. Set the status to `approved <date>` only after a yes to the PRD as it now stands.
   Done when each PRD is approved, or the user chose to keep it `draft`.

8. **Hand off.** Give the exact command, with only approved PRDs, in build order:

   ```
   /deliver-prd docs/prd/<a>.md docs/prd/<b>.md
   ```

   Put in only approved PRDs whose earlier PRDs in the build order are approved too, and that were not handed off before. `deliver-prd` does not read the status line, so a `draft` PRD in the command would be built, and a PRD handed off twice would be built twice. Mark each PRD in the command `handed off <date>` in the notes. Name each PRD left out and why. If none is ready, give no command. If an earlier PRD in the build order was handed off in an earlier command, say to run this one only after that run's PRs have merged. If the PRD files in the command are not on the remote default branch, `deliver-prd` can't build them: it reads them from the checkout it runs in, and its task worktrees start from the remote default branch. Ask with the question tool whether to commit them on a new branch and open a PR (recommended), or leave them for the user. On yes, leave the user's checkout on its branch and do it in a temporary worktree:
   - `git worktree add -b docs/cleanup-<slug> <notes folder>/commit origin/<default>`; if the branch name is taken, pick another
   - copy only the PRD files in the command into it, `git add` exactly those paths, and commit
   - `git push origin docs/cleanup-<slug>:refs/heads/docs/cleanup-<slug>`, with the explicit refspec so the push can't land on another branch
   - open a PR with the harness's PR tool or `gh pr create`, and give its link
   - `git worktree remove <notes folder>/commit`
   - delete each PRD file from the checkout only if `cmp` shows it is the same as the committed copy. Left untracked, it would block the pull that brings the merged PR in. Say the PRDs now live on the branch, and edits go there.
   - say the `/deliver-prd` command runs after that PR merges

   If any step fails (push refused, no PR tool), stop there, undo nothing the user would lose, and give the user the commands left to run.
   Whatever the answer, then delete everything in the notes folder except `notes.md`.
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
| JS / TS | `npx knip@<v>`; `npx madge@<v> --orphans <src dir>`, with `--extensions ts,tsx --ts-config tsconfig.json` for TypeScript (without them it sees no `.ts` file); drop the real entry points from its list | `npx jscpd@<v> <dir>` | `npx -p @stryker-mutator/core@<v> -p @stryker-mutator/<runner>-runner@<v> stryker run --testRunner <runner> --mutate <paths> --reporters json`; the JSON report lists each mutant's status |
| Python | `uvx vulture@<v> <dir>`; `uv run --with deptry==<v> deptry .` (in the project's environment, so it sees the installed packages) | `npx jscpd@<v> <dir>` | `uv run --with mutmut==<v> mutmut run`, then `uv run --with mutmut==<v> mutmut results` to list the survivors (in the project's environment, so its imports resolve) |
| Go | `go run golang.org/x/tools/cmd/deadcode@<v> ./...` | `npx jscpd@<v> <dir>` | none known; use coverage (`go test -coverprofile`, which reports blocks, not branches) |

`<v>` is the exact version you ran; never write `@latest` into the notes or a PRD. Check each tool's current flags with `--help` before you rely on them. An empty result is suspicious: confirm the tool saw the files (for example, that it counted the modules in scope) before you record "nothing found". Git gives the hot spots in any language: `git log -n 200 --name-only --format=` counted per file. A tool's output is a lead, not a finding. Triage it like anything else.

Test requirements need a mutation run that works unattended. So in step 2, if the scope has test candidates, try the mutation tool in the scratch clone on the modules each test candidate touches. Start with the smallest module, and cap every trial at 20 minutes: run it in the background and stop it at the limit (`timeout 1200` where it exists; stock macOS has none, so use the harness's background time limit or kill it yourself). Never wait out a slow run: one stopped at the cap means the coverage fallback for that module. Install the mutation tool and what it needs beside it (for example the framework's compiler) into a tools folder in the notes folder, never into the clone's manifest. Record per candidate the exact command that worked (including dependency setup, the paths it mutates, how it lists surviving mutants, and its output folders), its score and how long it took, or why it failed. A task runs it at least twice (before and after), within `deliver-prd`'s per-task time limit. So if one run takes more than about 20 minutes and you can't narrow the paths below that, use the coverage fallback. A task can't fix a mutation setup on its own, so a tool that did not run here also means coverage. For the fallback, also run the coverage command here and record it, with the branches (or blocks, where the language reports no branches) it gives per file (see The PRD).

Compare runs with `scripts/keys.mjs`: `keys.mjs mutation <report.json>` for a Stryker JSON report, `keys.mjs coverage <coverage-final.json> <root>` for istanbul or v8 JSON coverage, then `keys.mjs diff mutation|coverage <before> <after>`. Its keys use source text, so moved lines still match. Compare two runs at the base commit and record that they match: if two runs on the same code differ, the comparison proves nothing. If coverage keys span whole functions (v8 ranges can), any edit inside one drops its key: use the repo's istanbul provider if it has one, or say in the Check that such keys are judged by their text. For tools `keys.mjs` doesn't read (mutmut, Go coverage), the Check says how to match results by source text, not by line. If neither mutation nor coverage runs in the clone (tests need services, secrets or data it lacks), the test candidate can't be proven: tell the user, and drop it or rate it `Speculative` before step 4.

## Asking

- Claude Code's question tool takes at most 4 questions per call and 2 to 4 options per question. Other harnesses have other limits, and some have no `multiSelect`: use the limits of the tool you have, and without `multiSelect` ask one yes or no question per candidate. The user can always type their own answer.
- Context that doesn't fit in a question or its option descriptions (the ranked summary, a PRD) goes in a message just before the call. In T3 Code, mid-turn, send it with `send_to_user`.
- Without a question tool (for example Codex outside Plan mode), ask in plain text instead: number each question, and give your recommended answer worded so "yes" takes it.

## The PRD

The reader is `deliver-prd` and its task sessions. `deliver-prd` splits each PRD into tasks, gives each task an excerpt of the requirements it covers, and runs `deliver` on it unattended. So each requirement must make sense on its own, and nothing may be left for the session to ask.

A task session sees only its requirements, never the rest of the PRD. So everything a task needs sits inside the requirement: its paths, its evidence, what it must leave alone, its check and its decisions. The PRD-level sections (Evidence, Must not touch, Decisions) are for the user and for `deliver-prd`'s planning.

- **Id.** 2 to 4 capital letters, unique among the PRDs in `docs/prd/`. Requirements are `<Id>-R1`, `<Id>-R2`, ... in one sequence. Never renumber or reuse an id once the PRD is approved.
- **One claim each.** Each requirement is one change someone can observe, written as a claim that can be false. For example: "`src/legacy/export.ts` and its test no longer exist, and nothing imports them." A requirement must change code: there is no requirement that only reports.
- **Paths, and their evidence.** Unlike a feature PRD, a cleanup names exact paths and symbols, and line numbers where they help. Paths go stale: `deliver-prd` runs tasks one at a time, each on a newer base. So each requirement has an `Evidence:` line: the pinned command or the reading that found it, and what it showed at the base commit. For a requirement with a `Needs:` line, apply its prerequisites in the scratch clone, rerun the evidence there, and record what it shows after them, since that is what the task will see. Then comes the fixed `Before building:` line from the template, written out word for word, because it is the only place a task learns the rule. It says: once the requirements on its `Needs:` line are in place, rerun the evidence and compare paths and symbols (not line numbers). If the user's answer in the brief has rescoped the requirement, compare against that. If the evidence no longer holds, build nothing for the whole task and end with `Result: park`. The park question offers drop, or rescope with a revised claim and `Check:` written out, and recommends one. `deliver-prd` keeps an approved check fixed unless the user's answer accepts a new one, so a rescope without a revised check would run against the stale paths. `park` puts the question in `deliver-prd`'s needs-your-call list, so the user's answer brings the task back. A task never widens scope to make up for stale evidence.
- **Keep lines.** Each requirement has a `Keep:` line naming what it must leave alone: public interfaces the user chose to keep, files with hidden users found in triage, cascade items kept on purpose, and code an ADR protects. Write `Keep: none` when nothing applies.
- **Needs lines.** A requirement that only works after another one (a restructure after the test that guards it, a deletion after its last caller goes) has a `Needs: <Id>-R<n>` line, written as "Needs: <Id>-R<n>, built and merged in an earlier task". The prerequisite must be its own task: `deliver` takes the "before" result on the unchanged code, so a guard test and the restructure it guards can't share a task. Leave it out when nothing applies.
- **Checks keep behaviour.** Each `Check:` line is in the form `deliver` uses for a success check: what is checked, how, the threshold, and where. `deliver` hands it to `verify-changes`, which says `INCONCLUSIVE` when no command exercises the touched code, and `NOT VERIFIED` when before and after differ. So write each check so it can reach `VERIFIED`:
  - **The change happened, with a threshold:** a grep, an import graph, a tool's output diff, a line count, or a mutation or coverage comparison. Everything expected to differ between before and after goes here, never in the "same result" part.
  - **Behaviour stayed:** a named command gives the same result before and after, and it exercises the touched code. "Same result" means every test that remains has the same pass or fail, with no new failures. Name in the Check, by name, the tests the requirement removes, since they are missing after. Pick the command by the change:
    - Restructure, inline, merge duplicates, remove slop: the tests at the seam that covers the code (name it), plus typecheck where the repo has one. Add a CLI run or a request where tests are thin. The command must not consist only of tests the requirement removes.
    - Delete dead code: no test runs dead code, so name the commands that do read it, and say so in the Check: the typecheck or lint whose file set includes the deleted paths, and the pinned evidence command, whose import graph covers them. Change part: before, the evidence command lists the paths as unused; after, they are gone, and it reports nothing new as unused, apart from the cascade the requirement deletes or keeps. Same-result part: the build, typecheck and suite. Add the build output size within a stated tolerance where the repo builds a bundle.
    - UI: if a touched path counts as UI (per the project verify skill, or any UI code, styles or assets without one), the Check uses that verify skill's way of driving the app (or a browser or CLI drive when there is none), with before and after screenshots of each touched screen. A unit test is the wrong place for a UI change.

  If no test covers a behaviour a restructure touches, add a requirement before it that writes that test at the highest seam the repo has, and give the restructure a `Needs:` line for it. That test passes on the current code, so its check is also "keeps behaviour". The test passes on the base (copied in) and after. To show the change happened: the test file is new, and a named one-line break of the behaviour (written in the Check) makes it fail, then gets reverted.
- **Behaviour changes.** A requirement the user accepted as `changes behaviour` in step 5 (a removed swallow-and-default, a removed supported option) says so in its claim and a `Decided:` line. Its Check is "adds or fixes behaviour": a test that fails before and passes after, showing the new behaviour (the error now surfaces, the option is now rejected), plus the same-result part for everything else. Tests that assert the old behaviour are named in the Check as rewritten into that test, and are left out of the same-result part and the mutation rule.
- **Test cleanups prove coverage stays.** A requirement that removes, merges or rewrites tests has a `Covered by:` line: for each affected test, the behaviour it covered and the test that still covers it, or "only removed code". Unless every affected test is "only removed code", its `Check:` adds a mutation run with the exact command recorded in step 2. The command is limited to the modules that remain. Mutants are matched by file, mutator and original code with `keys.mjs diff mutation`: each one killed before is killed after, and a mutant whose site was removed with the code is listed by name, not counted as a pass. If no mutation tool ran, or it was too slow, use the coverage command recorded in step 2 instead, with `keys.mjs diff coverage`: no branch (or block) in those modules that was covered before is uncovered after, except ones in removed code, listed by name. A steady percentage is not enough, since a lost branch can hide behind a new one. Say which one in a `Decided:` line. The Check names the tool's output folders and says they are not committed.
- **Short checks.** A Check holds commands, thresholds and names, not reasons: the why goes in the PRD's Evidence or Decisions sections. Tool setup a task needs is one install line into a tools folder outside the repo. The comparison is a `keys.mjs` command, never a description of how to compare.
- **Decided lines.** Under each requirement, one `Decided:` line per settled decision it rests on, from step 5, including defaults taken and the default of each open question, marked `default`. Without it, a task session would park on a hard question that is already settled, or quietly decide an easy one the other way.
- **Out of scope.** Each item with a reason, including the candidates from the same theme the user did not pick.

## Done

- The PRDs are in `docs/prd/`, approved or knowingly `draft`, with no `{{fill:` left.
- Every requirement stands alone: its paths, an `Evidence:` line with the `Before building:` rule, a `Keep:` line, a `Needs:` line where it has prerequisites, a `Check:` that proves the change and the kept behaviour, and a `Decided:` line for each decision it rests on. No hard-to-undo question is open in an approved PRD.
- The rejections for good are in `rejected.md`.
- The scratch clone, tool folders, reports and logs are deleted; the notes folder holds only `notes.md`.
- The PRDs in the command are on the remote default branch or in an open PR, or the user chose to leave them uncommitted.
- The user has the `/deliver-prd` command with only the ready PRDs, or knows why there is none.
- The notes say `Current step: done`, or `7 approve` while a PRD is still `draft`.
