---
name: deliver
description: Take a task from idea to a merged PR without supervision. Run `/deliver <task>` to go all the way to merge, or `/deliver ready <task>` to stop when the PR is ready to merge.
disable-model-invocation: true
argument-hint: "[ready] <task>"
---

You run the whole delivery alone: plan, build, prove, cross-review, open the PR, watch it, and merge. The user has left. Nobody answers questions quickly, so decide small things yourself and record each decision in the run log.

## Modes

- `/deliver <task>`: go all the way to merged.
- `/deliver ready <task>`: same flow, but never merge.
  - Before step 1, turn off auto-merge and leave any merge queue on the PR, if a PR exists.
  - Check again before each push. Someone may have turned it back on.
  - The final verdict is one of `Ready to merge`, `Waiting for required approval`, or `Blocked`.

If the first word of the arguments is `ready`, use ready mode. The rest is the task.

## Run log

Keep the log at `~/.local/state/mstack/runs/<repo>/<slug>/log.md`. Make `<slug>` a short name for the task, in lowercase with dashes. This folder is outside the repo, so nothing from it can be committed.

The log starts with one line near the top: `Current step: <n or reported>`. Update that line in place. Never add a second "Current step" heading or line.

Below it, each of these is one heading. Append to the heading, do not add a new one:
- Task
- Branch: the branch name, filled in when you create the branch
- Success check
- Plan
- Decisions: every decision you made without asking, with the reason
- Evidence: links to evidence
- Crosscheck ledger
- Worktrees: the `git worktree list` output from intake, then every worktree and temp folder this run creates, added when you create it. This includes the worktree of each delegated checker or reviewer, added when it starts
- Report: the final report and the `Result:` line (see Report)

Update it after each step. On resume (after a restart or after context compaction), read the log first, then continue at the current step. Do not start over.

**Resume in a new session.** A brief from `deliver-prd` may say to resume an existing run, because the first session died. Read the log at the brief's slug. Check the branch and the PR state (open, merged, closed, checks). Continue from `Current step`, and fix the log first if it disagrees with the branch or the PR. Do not restart intake or rewrite the success check.

## Flow

Each step ends with a condition. Do not move on until it is true.

1. **Intake.** Restate the goal and what is out of scope. Write the **success check** before any code. It is a claim that can be shown false. It names the condition, how it is checked, the threshold, and where it is checked (unit, CLI, running app, browser). Never weaken it later. Record the output of `git worktree list` under Worktrees in the log, so you can clean up at the end.
   Done when the success check and the worktree list are in the log.

   **Started by `deliver-prd`.** If the task comes from a `deliver-prd` brief, the brief gives the success check, the run-log slug and the absolute path of the run log. Use the success check as is: do not rewrite or weaken it. Use the brief's log path as given. The brief's Mode line sets the mode.
2. **Plan.** Small task: a few lines in the log. Big task: a short plan with ordered steps. Give edits to subagents when your harness has them.
   Done when the plan is in the log.
3. **Build.** Make the smallest change that meets the success check. Work on a branch, never the default branch, and record its name under Branch in the log. Commit in steps. Get the "before" result first:
   - Adds or fixes behaviour: write the failing test or repro first. Run it. Save the failing output to the run folder. Commit the test where the repo has tests. Then write the fix.
   - Keeps behaviour: run the behaviour command on the unchanged code first. Save its output to the run folder.

   Done when the "before" result is saved and the change is committed on the branch.
4. **Verify.** Use the `verify-changes` skill. Then branch on its verdict:
   - `VERIFIED`: continue.
   - `NOT VERIFIED`: fix, then verify again. Try at most 3 times. If it still fails, take the unverified path.
   - `INCONCLUSIVE`: take the unverified path at once.

   The **unverified path**: open a draft PR, put `Unverified: <what and why>` at the top of the body, skip crosscheck, never merge, and go to step 9.
   Done when the verdict is `VERIFIED` or the unverified path is taken.
5. **Crosscheck.** Use the `crosscheck` skill on the local diff, before the PR exists. Fix the accepted findings. Then use the `verify-changes` skill again for those fixes, without its independent check. The independent check runs once per delivery, unless a fix changes behaviour.
   Done when the ledger has no open `blocker` or `should`, or a dispute is recorded (see Unattended rules).
6. **Open PR.** Fetch and rebase on the latest default branch first. Write the body from `PR-TEMPLATE.md` in this skill's directory. Link the PR to the thread when the harness can.
   Done when the PR exists and its body has the problem first, `## Verification`, and `## Crosscheck`.
7. **Watch.** Follow the waiting rules below. Fix real CI failures and bot findings. Verify each fix before you push it. Rebase when the PR is behind.
   Done when the merge gate passes, the watch limit is reached, the run is blocked, or only item 3 cannot pass for a reason waiting does not change (see Merge gate).
8. **Merge gate.** `/deliver` only. Check every item below on the latest commit. If all pass, merge. In ready mode, do not merge: pick the verdict instead.
   Done when the PR is merged, or the verdict is chosen.
9. **Report.** First clean up. Remove every worktree and temp folder that the log's Worktrees heading lists as made by this run, including delegate worktrees. Run the cleanup after the delegates have finished. Never remove your current checkout, an intake worktree, or one you don't recognize. Then compare `git worktree list` with the intake list. Name every other new worktree under Leftovers in the report. Then use the report shape below.

## Unattended rules

### Waiting on the PR

**In T3 Code:**
1. Link the PR, then call `watch_pull_request` with `until: "merged"`, so the thread stays working through bots and the merge gate.
2. End the turn. T3 wakes you on each PR event.
3. Call `unwatch_pull_request` before the final report and before any question.
4. Never run `pr-wait`, `sleep` loops, or Monitor here.

**Everywhere else:** do not end the turn while checks or bots are pending. Nobody will wake you. Run `scripts/pr-wait` from this skill's directory, by absolute path:

```
<this skill's directory>/scripts/pr-wait <pr|url> [--repo owner/name] [--until green|any-change] [--interval 20]
```

- In Claude Code, run it under Monitor with timeout 1800000 ms (Monitor's maximum; 600000 ms in a `claude -p` run). Start it again after each timeout, after each push, after exit code 1, and after a resume.
- In other harnesses, run it as one long command.
- Exit code `0`: the condition is met, or the PR is merged. Exit code `1`: something needs action. Exit code `2`: bad input, or another watcher is already running for this PR.
- Each stdout line is one event. Act on events that need action: a failed check, a new comment, behind base. Stay silent on the others.

### Other rules

- **Disputed finding.** If a crosscheck finding is still disputed after 2 replies, do not merge. Record both sides in the PR and report.
- **No project verify skill.** Do not create one during a run. It is a big change outside the task. Suggest `/create-verify-skill` in the report.
- **Limits.**
  - Crosscheck: 3 rounds, or 5 for security, auth, data loss, or concurrency.
  - CI: retry a flaky check at most 2 times.
  - Watching: 2 hours. Then stop at ready and report.
- **Asking.** Use the harness question tool: `AskUserQuestion` in Claude Code, `request_user_input` in Codex. Never ask in a plain message. If no answer comes, take the safe path: draft PR, no merge, report. Ask only when you truly cannot choose. Under a `deliver-prd` brief, never ask: take the safe path and put the question at the top of the report.

## Merge gate

All of these must be true on the latest commit:

1. The proof covers every change in the diff, including review fixes and real conflict fixes.
2. The `verify-changes` verdict is `VERIFIED`.
3. Crosscheck has no open `blocker` or `should`, and at least one reviewer ran on a different model.
4. Required checks are green. Other checks are green too, with one exception (see Checks that are red on the base, and Checks skipped because of a red-on-base check).
5. Review bots have finished. Each finding is fixed or dismissed with a written reason.
6. No human review is requesting changes.
7. The branch is up to date with the default branch, and GitHub reports it as mergeable. Run `git fetch` right before merging.

Merge with the method the repo already uses. Never use `--admin` or any other bypass.

**Checks that are red on the base.** A check that is also red on the base branch does not block item 4 only if all three are true:
- (a) It is not a required check. Find the required checks with `gh pr checks <pr> --required`. If GitHub says branch protection is not available on the repo's plan, no check is required. If you cannot tell for any other reason (an error, a permission 403), treat every check as required.
- (b) This PR does not make it worse: no new failures. Run the full check on the merge base and on the branch head, in clean checkouts, with the same packages, suites and flags. Do not let it stop at the first failing package (for example, use `--continue`). Write one line per failure: the file or test name and the error code or message, with line and column numbers removed. Keep duplicates. Every line in the branch's list must appear in the base's list at least as many times. If the check stops early, prints no per-failure lines, or gives different results on reruns, this exception does not apply and the check blocks.
- (c) The PR body says so in one line at the top.

A required check must be green. No exception. If a required check is red on the base, or skipped because of one, do not widen the task to fix the base and do not wait out the watch limit. Stop watching, and report the PR as blocked on item 4. If the PR makes any check worse, it blocks.

A flaky failure is not a red-on-base failure. Retry a flaky check at most 2 times. If it still fails, it blocks.

**Checks skipped because of a red-on-base check.** Sometimes CI skips a job only because it depends on a check that is red on the base (for example, a test job with `needs: lint-typecheck`). Confirm that dependency in the workflow file, and confirm that the red check passes the rule above. Then the skipped job does not block item 4 only if all three are true:
- (a) It is not a required check (found the same way as above).
- (b) You ran all of the job's steps yourself, on clean checkouts of the merge base and the branch head, with the same flags and environment variables as CI, and compared the results with the failure-list rule above. If the job passes on the base, it must pass on the branch. If the job needs something you cannot match locally (a CI service such as a database, secrets, another OS, or a matrix target), this exception does not apply and the job blocks.
- (c) The PR body's top line names it.

**Merging into production.** Merging counts as touching production when a merge into the base branch triggers a production deploy. Check the CI/CD workflows, such as `.github/workflows/*`, for deploys on push to the base branch. If one exists, `/deliver` does not merge. It stops at ready, in both modes, with the verdict `Ready to merge` and the note `needs your decision: merge deploys to production (<workflow file>)`.

**Item 3 cannot pass by waiting** in two cases: the crosscheck was same-model only, or a dispute is recorded. Waiting does not change either one. So if item 3 is the only item that cannot pass, and it fails for one of these two reasons:
- Keep watching only until the other items pass.
- Then stop at ready. Do not merge. Do not wait for the 2-hour limit.
- Say why in the report: `needs your decision: <same-model review | disputed finding Cn>`.

This applies in both modes. `/deliver` does not merge in this case.

Ready-mode verdicts:
- `Ready to merge`: all 7 items pass. Also use it when only item 3 fails for the two reasons above, and the other items pass. Add the note `needs your decision: <same-model review | disputed finding Cn>`.
  - Also use it when all 7 items pass but the merge deploys to production. Add the note `needs your decision: merge deploys to production (<workflow file>)`.
- `Waiting for required approval`: items 1 to 5 and 7 pass, and the repo needs a human approval you do not have.
- `Blocked`: any other failure. Say which item.

## Authority

Allowed without asking:
- create branches
- commit and push to the PR's own branch, including `--force-with-lease` after a rebase
- run any test, dev server, browser, or simulator needed for proof
- open the PR
- merge (`/deliver` only, only when the gate passes, and only when the merge does not deploy to production)

Never:
- touch production (a merge that triggers a production deploy counts, see Merge gate)
- delete data
- change things outside the repo
- force-push any other branch
- close PRs
- push to the default branch
- bypass branch protection

## Report

Put these in this order:
1. Open questions, first, each with the default you took.
2. PR link, and the merge commit or the ready verdict.
3. Proof: the `verify-changes` verdict and its `## Verification` summary.
4. Crosscheck: reviewers, rounds, open ledger items.
5. Every decision made without asking.
6. What stayed unverified. With no project verify skill, say so and suggest `/create-verify-skill`.
7. Leftovers: worktrees you did not remove (harness-made or unknown), or "none".

Take the facts from the run log. Write the report into `log.md` under the `Report` heading. Add one line to it: `Result: merged <sha> | ready <reason> | draft <reason> | blocked <item> | park <question>`. Then set `Current step: reported`. A hard-to-undo stop uses `Result: park`, with the question, its options and a recommended one in the report.

Done when the log's current step reads `reported`.
