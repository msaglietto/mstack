---
name: verify-changes
description: Prove that a change does what it claims, with a before and after run and a clear verdict. Use when the user asks to verify or prove a change, or when called from the `deliver` skill.
---

Proof means a command that shows the change did what it claims. If the change adds or fixes behaviour, the command fails before and passes after. If the change keeps behaviour, the command gives the same result before and after. Green tests alone are not proof. Work through the steps in order.

## Steps

1. **Success check.** Use the one from intake. If you were called alone, write one now: a claim that can be shown false, with the condition, how it is checked, the threshold, and where it is checked (unit, CLI, running app, browser). Also state the change type:
   - **adds or fixes behaviour**: something new works, or something broken is repaired.
   - **keeps behaviour**: refactor, rename, performance work, dependency bump, cleanup.

   Also state whether it is a **UI change**: the diff changes anything a user sees on a web or mobile screen. A project verify skill says which paths count as UI (and may have a script that decides it); without one, any change to UI code, styles or assets counts. A UI change needs before and after screenshots of every touched screen (steps 2 and 3).

   Done when the claim, the type and the UI answer are written down.
2. **Before.** If the caller already holds a "before" result from the base, reuse it. Otherwise get it without disturbing the current checkout:
   1. Create a temporary worktree at the merge base: `git worktree add <tmp> <merge-base>`.
   2. Run the command there. If the new test file is part of the change, copy it in first.
   3. Save the output.
   4. Remove the worktree: `git worktree remove <tmp>`.

   Pick the command by change type:
   - Adds or fixes behaviour: pick one command that fails on the base. Where the repo has tests, the failing test should be committed before the fix. If there is no good place for a test, say so in the report.
   - Keeps behaviour: pick a command that shows the behaviour. Use tests that cover the touched code, a CLI run, a request, or a screenshot. For performance work, also measure the metric and state the threshold.

   For a UI change, also take a screenshot of every touched screen on the base, in the worktree before you remove it, with fixed data, viewport and steps. Pair each with a check that can fail; a screenshot alone is not proof.

   Done when you hold a "before" result: a failing one, or for "keeps behaviour" a recorded one, plus the before screenshots for a UI change.
3. **After.** Run the same command again on the branch, with the same data and the same environment. For performance work, measure the metric again. For a UI change, take the same screenshots again, with the same names.
   Done when you hold an "after" result, plus the after screenshots for a UI change.
4. **Verdict.** Pick exactly one.

   Adds or fixes behaviour:
   - `VERIFIED`: before failed, after passed, in the right place.
   - `NOT VERIFIED`: after still fails, or the before result did not fail.
   - `INCONCLUSIVE`: the change cannot be proven here.

   Keeps behaviour:
   - `VERIFIED`: before and after give the same result. For performance work, the metric also meets the threshold.
   - `NOT VERIFIED`: the results differ, or the metric misses the threshold.
   - `INCONCLUSIVE`: no command exercises the touched code.

   A UI change without before and after screenshots of every touched screen is `INCONCLUSIVE`, whatever else passed. A check run in the wrong place is `INCONCLUSIVE`. A unit test for a UI change is the wrong place. Green mocked tests do not prove a user flow. `INCONCLUSIVE` blocks "done".
5. **Independent check.** See below. Skip it only when the caller says it already ran.
6. **Lowered-bar scan.** Read the whole diff and look for each of these:
   - new `@ts-ignore` or `eslint-disable`
   - new `.skip` or `.only`
   - removed assertions
   - lowered thresholds or timeouts
   - stubbed code, or new `TODO`
   - in a project verify skill: a removed feature or entry point, or a weakened Proof line

   A tightened bar passes without comment. Report every lowered bar. If the scan cannot run, count it as a failure, not a pass.
   Done when each item is checked and the findings are listed.
7. **Evidence.** Save commands, before and after output, and screenshots.
   - Called from `deliver`: in its run folder.
   - Otherwise: in `~/.local/state/mstack/runs/<repo>/<slug>/`.

   For a UI change, the before and after screenshots go in `screenshots/before/` and `screenshots/after/` inside this folder, with the same file name on both sides. Attach them to the PR as the project verify skill says.

   Then write the `## Verification` section.
   Done when the files exist and the section is written.

## Project skill

Look for verify skills in `.agents/skills/verify-*/`. Claude Code also sees them under `.claude/skills/`. Use each one whose app the diff touches: the diff changes a file under its App root, or in a shared package that the app uses. Read its `features/index.md`. Each line there has a Touches part. Use it to find the features the diff touches.

- Start, check and drive the app with the skill's steps. Stop it with the skill's Stop steps.
- Prove the change through every entry point the map lists for each touched feature. One entry point is not enough.
- If a touched feature is `not driven yet`, write its full entry and drive it before the before and after runs. If you can't, list it under `Not verified`. Then the verdict can be `VERIFIED` only if the success check was proven another way, in the right place.
- If a part of the diff inside an app matches no Touches line (shared code, global styles, a repo-wide sweep), that is not a pass. Name the features it affects yourself, and treat them as touched. If you can't tell, list the gap under `Not verified`.
- An entry point behind a human-only login, or behind another item under Limits, is unreachable. List it under `Not verified`. Never count it as verified through another entry point.

**Add what you learn.** You may add features and entry points, fix Start or Drive steps that were wrong, add Watch-out notes, and mark entries `driven <date> <commit>`. Put these edits in their own commit, and list them in the PR.

**Don't lower the map.** Removing a feature or an entry point, or weakening a Proof line, is a lowered bar (see step 6). It needs a written reason.

**Map and app disagree.** If the app no longer does what a Proof line says, report it as a possible regression. Don't edit the map to match, unless the task is to change that behaviour. Then the map edit is part of the change, and the success check covers it.

Without a verify skill, use generic steps: run the CLI, drive a browser with Playwright or DevTools, or make HTTP calls. Write "no project verify skill" in the section, and suggest `/create-verify-skill` in your report.

## Independent check

One fresh agent checks that your proof is real.

**Give it:**
- the diff
- the task
- the success check
- the evidence
- the paths of the project verify skills in use, if any. Tell it to start and drive the app with them, not with probes of its own.
- a folder for its own evidence: `verify/cycle-<n>/` inside the evidence folder from step 7. Tell it never to make a new run folder.
- the cleanup rule, written into its prompt: before it returns, remove every worktree and temp folder it made, except its own harness-made checkout. The caller removes that one.

**Do not give it:** your reasoning, your plan, or your opinion of the result.

**Its only job:** rerun the proof, then try to break the behaviour. Code quality is not its job. The `crosscheck` skill covers that.

**Count only findings it proves by running code.** A guess is not a finding.

**Cycles:** at most 2. Each cycle is one check, then your fixes. If a finding is still open after cycle 2, the verdict is `NOT VERIFIED`.

**After it returns:** save its result first. Then run `git worktree list` and look for its temp folders. Remove its worktree: `git worktree remove --force <path>`, then `git branch -d <its branch>` (safe delete; if it refuses, leave the branch and note it). Also remove any worktree or temp folder it made itself. Note what you removed in the evidence. Never remove a worktree you did not record as the checker's.

**Pick the checker in this order:**
1. T3 `delegate_task`, sent to another provider. Use the Google model first. Use the OpenAI model only if Google is your own provider, or if the Google model is out of quota, fails to start, or fails before it returns a result. Record the reason when you fall back. Take the model and options from `../crosscheck/reviewers.md` (the installed `crosscheck` skill's folder). Use only the models listed there. Do not substitute a stronger model. Start it with `isolation: "worktree"`, because it runs and may change code. Record the worktree path T3 reports for it (from `task_status` or `t3_thread_read` of the child: `worktreePath`).
2. The user's `delegate-*` CLIs: the `delegate-grok`, `delegate-opencode`, and `delegate-jcode` skills.
3. A fresh subagent on the same model.

Record which one ran, and say so if it was the same model.

## Section format

```
## Verification

- Success check: <claim and where it is checked>
- Type: <adds or fixes behaviour | keeps behaviour>
- Command: <exact command>
- Before: <result on the base>
- After: <result on this branch>
- Verdict: <VERIFIED | NOT VERIFIED | INCONCLUSIVE>
- Checked by: <checker and model, or "same-model subagent">
- Lowered bars: <list, or "none">
- Not verified: <what stayed unproven, or "nothing">
- Screenshots: <PR link or file with the before/after table, or "no UI change">
- Project skill: <verify skills used, comma-separated, or "no project verify skill">
```

Finish by returning the verdict and the evidence folder path.
