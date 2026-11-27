---
name: verify-changes
description: Prove that a change does what it claims, with a before and after run and a clear verdict. Use when the user asks to verify or prove a change, or when called from the `deliver` skill.
---

Proof means a command that shows the change did what it claims. If the change adds or fixes behaviour, the command fails before and passes after. If the change keeps behaviour, the command gives the same result before and after. Green tests alone are not proof. Work through the steps in order.

## Steps

1. **Success check.** Use the one from intake. If you were called alone, write one now: a claim that can be shown false, with the condition, how it is checked, the threshold, and where it is checked (unit, CLI, running app, browser). Also state the change type:
   - **adds or fixes behaviour**: something new works, or something broken is repaired.
   - **keeps behaviour**: refactor, rename, performance work, dependency bump, cleanup.

   Done when the claim and the type are written down.
2. **Before.** If the caller already holds a "before" result from the base, reuse it. Otherwise get it without disturbing the current checkout:
   1. Create a temporary worktree at the merge base: `git worktree add <tmp> <merge-base>`.
   2. Run the command there. If the new test file is part of the change, copy it in first.
   3. Save the output.
   4. Remove the worktree: `git worktree remove <tmp>`.

   Pick the command by change type:
   - Adds or fixes behaviour: pick one command that fails on the base. Where the repo has tests, the failing test should be committed before the fix. If there is no good place for a test, say so in the report.
   - Keeps behaviour: pick a command that shows the behaviour. Use tests that cover the touched code, a CLI run, a request, or a screenshot. For performance work, also measure the metric and state the threshold.

   Done when you hold a "before" result: a failing one, or for "keeps behaviour" a recorded one.
3. **After.** Run the same command again on the branch, with the same data and the same environment. For performance work, measure the metric again.
   Done when you hold an "after" result.
4. **Verdict.** Pick exactly one.

   Adds or fixes behaviour:
   - `VERIFIED`: before failed, after passed, in the right place.
   - `NOT VERIFIED`: after still fails, or the before result did not fail.
   - `INCONCLUSIVE`: the change cannot be proven here.

   Keeps behaviour:
   - `VERIFIED`: before and after give the same result. For performance work, the metric also meets the threshold.
   - `NOT VERIFIED`: the results differ, or the metric misses the threshold.
   - `INCONCLUSIVE`: no command exercises the touched code.

   A check run in the wrong place is `INCONCLUSIVE`. A unit test for a UI change is the wrong place. Green mocked tests do not prove a user flow. `INCONCLUSIVE` blocks "done".
5. **Independent check.** See below. Skip it only when the caller says it already ran.
6. **Lowered-bar scan.** Read the whole diff and look for each of these:
   - new `@ts-ignore` or `eslint-disable`
   - new `.skip` or `.only`
   - removed assertions
   - lowered thresholds or timeouts
   - stubbed code, or new `TODO`

   A tightened bar passes without comment. Report every lowered bar. If the scan cannot run, count it as a failure, not a pass.
   Done when each item is checked and the findings are listed.
7. **Evidence.** Save commands, before and after output, and screenshots.
   - Called from `deliver`: in its run folder.
   - Otherwise: in `~/.local/state/mstack/runs/<repo>/<slug>/`.

   Then write the `## Verification` section.
   Done when the files exist and the section is written.

## Project skill

If the project has a `verify-<app>` skill, use it to launch and drive the app. Prove the change through every entry point its feature map lists for the touched features. One entry point is not enough.

Without one, use generic steps: run the CLI, drive a browser with Playwright or DevTools, or make HTTP calls. Write "no project verify skill" in the section.

## Independent check

One fresh agent checks that your proof is real.

**Give it:**
- the diff
- the task
- the success check
- the evidence
- a folder for its own evidence: `verify/cycle-<n>/` inside the evidence folder from step 7. Tell it never to make a new run folder.
- the cleanup rule, written into its prompt: before it returns, remove every worktree and temp folder it made, except its own harness-made checkout.

**Do not give it:** your reasoning, your plan, or your opinion of the result.

**Its only job:** rerun the proof, then try to break the behaviour. Code quality is not its job. The `crosscheck` skill covers that.

**Count only findings it proves by running code.** A guess is not a finding.

**Cycles:** at most 2. Each cycle is one check, then your fixes. If a finding is still open after cycle 2, the verdict is `NOT VERIFIED`.

**After it returns:** run `git worktree list` and look for its temp folders. If it left a worktree or temp folder of its own behind, remove it and note this in the evidence. Do not remove harness-made worktrees.

**Pick the checker in this order:**
1. T3 `delegate_task`, sent to another provider.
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
- Project skill: <verify-<app>, or "no project verify skill">
```

Finish by returning the verdict and the evidence folder path.
