# Design: deliver

Status: built (first slice). Used end to end twice on candelight: PR #3 (stopped at ready, the merge deploys to production) and PR #4 (a repo-wide lint fix in ready mode, with the 3-provider panel). `pr-wait` has not run in a real session yet. Under T3 the skill uses `watch_pull_request` instead. `pr-wait`'s reading of required checks is covered by the unit tests only.

Where this document and the skills differ, the skills win.

## Goal

I give the agent a task and walk away. The agent plans, builds, verifies, gets a cross-model review, opens a PR, watches CI and review bots, and merges. Or it stops when the PR is ready to merge, if I asked for that.

When it cannot decide something alone, it does **not** stall and does **not** merge. It stops at "ready", leaves the PR open, and puts the open question at the top of its report.

## Pieces

| Piece | Kind | Invoked by | Job |
|---|---|---|---|
| `deliver` | skill | me (`/deliver`), or `deliver-prd` for a task I approved at its checkpoint | Runs the whole flow below. |
| `verify-changes` | skill | model, or me | Proves that a change does what it claims. |
| `crosscheck` | skill | model, or me | Gets reviewers on other models to check a diff, in limited rounds. |
| `pr-wait` | script (in `deliver/scripts/`) | `deliver` | Waits for PR events (checks, comments, merge state) and prints one line per event. |

`deliver-prd` runs `deliver` over the tasks of one or more PRDs. See [deliver-prd.md](deliver-prd.md).

`create-verify-skill` writes a per-project `verify-<app>` skill (start, ready check, drive, evidence, stop, limits, feature map). `verify-changes` uses it when it exists and falls back to generic steps when it doesn't. See [create-verify-skill.md](create-verify-skill.md).

## Modes

- `/deliver <task>`: go all the way to merged.
- `/deliver ready <task>`: same flow, but never merge. Turn off auto-merge and leave any merge queue before starting.

## Flow

1. **Intake.** Restate the goal and what is out of scope. Write the **success check** before any code: a claim that can be shown false, made of the condition, how it is checked, the threshold, and where it is checked (unit, CLI, running app, browser). The success check cannot be weakened later. Intake records `git worktree list` in the run log.
2. **Plan.** Small task: a few lines in the run log. Big task: a short plan with ordered steps. Hand edits to subagents when the harness has them.
3. **Build.** Make the smallest change that meets the success check. Work on a branch, never the default branch, and commit in steps. Get the "before" result first:
   - Adds or fixes behaviour: write the failing test or repro, run it, save the failing output to the run folder, and commit the test where the repo has tests. Then write the fix.
   - Keeps behaviour: run the behaviour command on the unchanged code first and save its output.
4. **Verify.** Run `verify-changes`. The next step depends on the verdict:
   - `VERIFIED`: continue.
   - `NOT VERIFIED`: fix and verify again, at most 3 times. If it still fails, open a **draft** PR marked unverified (see Unattended rules), skip crosscheck and merging, and report.
   - `INCONCLUSIVE` (the change cannot be proven here): same as above. Draft PR, no crosscheck, no merge, report.
5. **Crosscheck.** Run `crosscheck` on the local diff, before the PR exists. Fix the accepted findings, then rerun `verify-changes` for those fixes without the independent check. The independent check runs once per delivery, unless a fix changes behaviour.
6. **Open PR.** Rebase on the latest default branch first. The body leads with the problem and includes `## Verification` and `## Crosscheck` sections. No AI or model attribution.
7. **Watch.** Use the harness PR watch if there is one, otherwise `pr-wait`. Fix real CI failures and bot findings, and verify each fix before pushing it. Rebase when the PR is behind.
8. **Merge gate** (`/deliver` only). See below.
9. **Report.** First clean up every worktree and temp folder the run log lists as made by this run, including delegate worktrees, after the delegates have finished. Never remove the current checkout, an intake worktree or one the run does not recognize. Then: PR link, merge commit or "ready" verdict, proof, crosscheck result, every decision made without asking, the open questions first, and leftover worktrees the run did not remove. The report is written into the run log under a `Report` heading, with one line `Result: merged <sha> | ready <reason> | draft <reason> | blocked <item> | park <question>`, before `Current step: reported`.

### Unattended rules

- **Waiting on the PR:**
  - **In T3 Code:** link the PR, call `watch_pull_request` with `until: "merged"` (so the thread stays working through bots and the merge gate), then end the turn. T3 wakes the agent on each PR event. Do not run `pr-wait`, sleep loops or Monitor. Call `unwatch_pull_request` before the final report or before asking a question.
  - **Elsewhere:** run `pr-wait`, under Monitor in Claude Code or as one long command, and do not end the turn while checks or bots are pending. Nobody will wake the agent again.
- **If something cannot be proven:** open the PR as a draft, write `Unverified: <what and why>` at the top of the body, never merge, and report.
- **If a crosscheck finding is still disputed after 2 replies:** do not merge. Record both sides in the PR and report.
- **Limits:**
  - crosscheck: 3 rounds, or 5 for security, auth, data loss or concurrency
  - CI: retry a flaky check at most 2 times
  - watching: 2 hours, then stop at "ready" and report
- **Asking:** use the harness question tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex), never a plain message. If no answer comes, take the safe path above. Under a `deliver-prd` brief, never ask: take the safe path and put the question at the top of the report.

## verify-changes

Works in any project:

1. **Success check from intake.** If called alone, write one first.
2. **Before.** Two change types:
   - **Adds or fixes behaviour:** pick one command that fails on the base. Where the repo has tests, the failing test is committed before the fix. If there is no good place for a test, say so in the report.
   - **Keeps behaviour** (refactor, rename, performance work, dependency bump, cleanup): pick a command that shows the behaviour, such as tests that cover the touched code, a CLI run, a request, or a screenshot. For performance work, also measure the metric and state the threshold.

   If the caller already holds a "before" result from the base, reuse it. Otherwise get it without disturbing the current checkout: create a temporary worktree at the merge base (`git worktree add <tmp> <merge-base>`), run there (copy in the new test file if the test is part of the change), save the output, then remove the worktree (`git worktree remove <tmp>`).
3. **After.** Rerun the same command with the same data and environment. For performance work, measure the metric again.
4. **Verdict:** exactly one of `VERIFIED`, `NOT VERIFIED` or `INCONCLUSIVE`. For "adds or fixes behaviour", `VERIFIED` means before failed and after passed. For "keeps behaviour", it means before and after give the same result (and the metric meets the threshold, for performance work). `INCONCLUSIVE`, or a check run in the wrong place (a unit test for a UI change), blocks "done". Green mocked tests do not prove the user flow works.
5. **Independent check.** One fresh agent, on another model when available (pinned in `skills/crosscheck/reviewers.md`), gets the diff, the task, the success check and the evidence, but not the author's reasoning. Its only job is to ask whether the proof is real: rerun it, and try to break the **behaviour**. Code quality is not its job, because crosscheck covers that. Only findings it shows by running code count. At most 2 cycles. It saves its evidence in `verify/cycle-<n>/` inside the run folder and removes its own worktrees and temp folders. It runs in its own T3 worktree (`isolation: "worktree"`), because it runs and may change code. The caller records that worktree path, and removes the worktree and its branch once the result is saved.
6. **Lowered-bar scan of the diff.** Flag new `@ts-ignore`, `eslint-disable`, `.skip`/`.only`, removed assertions, lowered thresholds, and stubbed or `TODO` code, and in a project verify skill a removed feature or entry point or a weakened Proof line. A tightened bar passes silently. A lowered bar is reported. A scan that cannot run counts as a failure, not a pass.
7. **Evidence** goes in the run folder (see Run log): commands, before and after output, screenshots. The PR's `## Verification` section summarizes it: success check, command, before and after, verdict, who checked it, and what stayed unverified.

If the project has verify skills, use each one whose app the diff touches to start and drive the app. Prove the change through **every entry point** the feature map lists for the touched features. A touched feature that is "not driven yet" gets its entry written and driven first. A diff that matches no feature is not a pass. Runs may add to the map in their own commit, but removing from it is a lowered bar. Without a verify skill, use generic steps (run the CLI, a browser via Playwright or DevTools, HTTP calls), write "no project verify skill" in the PR, and suggest `/create-verify-skill`.

## crosscheck

- **Reviewers:** a panel of 3: one model from each of 3 providers, at high reasoning effort. The models are pinned in `skills/crosscheck/reviewers.md`. One is the author's own provider, run as a fresh reviewer with no context from the author's session. The other two are other providers. Reach the other providers in this order:
  1. T3 `delegate_task`
  2. my `delegate-*` CLIs (Grok, OpenCode, Jcode)

  The own-provider reviewer is a native fresh subagent. This is the normal way, not only a fallback. If fewer than 3 providers are reachable, run with what is reachable and record the missing providers. Never swap one provider for another silently. The PR records which reviewers ran and the author's model. T3 reviewers start with `isolation: "shared"`: they are read-only and read the diff in the author's checkout. The author does not edit, commit or switch branches while a round's reviewers run, and fixes after all of them have returned.
- **Brief (read-only):** repo, base SHA, the exact `git diff <base>` command, intent, out of scope, success check and check results. Reviewers must not edit, commit, push, comment, or start subagents.
- **Severity:**
  - `blocker`: the intended case is wrong.
  - `should`: a real bug that users will hit, within the intent.
  - `nit`: everything else. Another code path, a rare case, or a small cost counts as a nit, whatever label the reviewer gave it.
  - **Evidence rule:** a `blocker` or `should` needs proof, either a command or test that shows the bug, or an exact trace through the code (file:line, input, wrong output). Without proof, it counts as a nit.
- **Scores:** each reviewer adds `SCORE: <0-10>` after its verdict (10 = ready to merge as is, 7 = small fixes, 4 = real problems, 0 = wrong approach). Scores are reported only. They never decide when to stop or whether to merge. A missing score is written as "no score", never guessed.
- **Ledger:** each finding gets a stable id (`C1`, `C2`, ...) and a state: open, fixed, declined (with a reason), or follow-up.
- **Rounds:** one full review pass is one round. Check each result against the code as it arrives. Stop early when a round returns only nits.
- **Scope:** if review made the diff bigger, cut first. Prefer deleting or narrowing code over adding a new helper, lock or cache. Do not agree just to end the loop. Declined items become follow-ups in the PR.
- **Output:** a `## Crosscheck` section with the reviewers (and the author's model), the rounds, a table of each reviewer's verdict and score per round, and the open ledger items.

## pr-wait

Our own script: Python 3 standard library plus `gh`, no other dependencies.

- **Usage:** `pr-wait <pr|url> [--repo owner/name] [--until green|any-change] [--interval 20]`
  - `green`: all required checks have passed on the head commit.
  - `any-change`: exit on the first new event.
  - There is no `ready` mode. `deliver` checks the merge gate itself, so the script does not need to know which bots matter.
- **Stdout:** one line per real event, for example `#12 failed: <check> <link>`, `#12 comment from <user>`, `#12 behind base`, `#12 green on <sha>`, `#12 ready on <sha>`, `#12 merged`. Progress goes to stderr.
- **Exit codes:** `0` condition met or merged; `1` needs action; `2` bad input, or another watcher already running.
- **State:**
  - one lock per PR
  - state stored in `~/.local/state/mstack/pr-wait/`, so it cannot collide with tstack's watcher
  - the first run records a baseline and reports nothing
  - required checks are read from branch protection and rulesets, so a check that has not started counts as pending
  - two identical polls are needed before checks count as finished

## Merge gate

All of these must be true on the latest commit:

1. The proof covers every change in the diff, including review fixes and real conflict fixes.
2. The `verify-changes` verdict is `VERIFIED`.
3. Crosscheck has no open `blocker` or `should`, and at least one reviewer was on a different model.
4. Required checks are green. Other checks are green too, with one exception (see below).
5. Review bots have finished, and each finding is fixed or dismissed with a written reason.
6. No human review is requesting changes.
7. The branch is up to date with the default branch, and GitHub reports it as mergeable. Run `git fetch` right before merging.

Merge with the method the repo already uses. Never use `--admin` or other bypasses.

**Checks that are red on the base.** A check that is also red on the base does not block item 4 only if: (a) it is not a required check (read with `gh pr checks --required`; if that can't be read, every check counts as required, except when GitHub says protection is not available on the repo's plan); (b) the PR does not make it worse: run the full check to completion on clean checkouts of the base and the branch, write one line per failure with line and column numbers removed, keep duplicates, and every branch line must appear in the base list at least as often (a check that stops early, gives no per-failure lines, or is flaky can't use the exception); and (c) the PR body says so in one line at the top. A required check must be green, no exception. If a required check is red on the base, the run does not widen the task or wait; it stops and reports the PR as blocked. A job that CI skipped only because it needs a red-on-base check is treated the same way, using a local run of all its steps with CI's flags and environment. A job that needs CI-only services, secrets, or another OS can't use the exception.

**Merging into production.** A merge counts as touching production when merging into the base triggers a production deploy (check `.github/workflows/*` and similar for deploys on push to the base). Then `/deliver` does not merge. It stops at ready with the verdict `Ready to merge` and the note `needs your decision: merge deploys to production (<workflow file>)`.

**Item 3 cannot pass by waiting** when the crosscheck was same-model only, or when a dispute is recorded. If item 3 is the only item that cannot pass, and it fails for one of these two reasons, keep watching only until the other items pass. Then stop at ready: do not merge, and do not wait for the 2-hour limit. Say why in the report. This applies in both modes.

Ready-mode verdicts:
- `Ready to merge`: all 7 items pass. Also used when only item 3 fails for the two reasons above, with the note `needs your decision: <same-model review | disputed finding Cn>`. Also used when the merge deploys to production, with the note `needs your decision: merge deploys to production (<workflow file>)`.
- `Waiting for required approval`: items 1 to 5 and 7 pass, and the repo needs a human approval the agent does not have.
- `Blocked`: any other failure, with the failing item named.

## Authority

**Allowed without asking:**
- create branches
- commit and push to the PR's own branch, including `--force-with-lease` after a rebase
- run any test, dev server, browser or simulator needed for proof
- open the PR
- merge (`/deliver` only, only when the gate passes, and only when the merge does not deploy to production)

**Never:**
- touch production (a merge that triggers a production deploy counts)
- delete data
- change things outside the repo
- force-push any other branch
- close PRs
- push to the default branch
- bypass branch protection

## Run log

`~/.local/state/mstack/runs/<repo>/<slug>/` lives outside the target repo, so nothing can be committed by accident. `log.md` starts with one `Current step: <n or reported>` line, updated in place, never a new heading. Below it, the task, branch, success check, plan, decisions, evidence links, the crosscheck ledger and the report are each one heading, appended to. It lets a run resume after context compaction or a restart. It is the source for the final report. A Worktrees heading holds the intake `git worktree list` and every worktree and temp folder the run creates, including the worktree of each delegated checker or reviewer, added when it starts. Before the report, the run removes what that heading lists as its own, and lists other new worktrees as leftovers. The independent checker saves its evidence in `verify/cycle-<n>/` inside the run folder.

## Repo layout (this slice)

```
skills/
  deliver/SKILL.md
  deliver/PR-TEMPLATE.md
  deliver/scripts/pr-wait
  verify-changes/SKILL.md
  crosscheck/SKILL.md
scripts/
  link.sh              # symlink skills/* into ~/.claude/skills and ~/.agents/skills
  check-frontmatter    # name matches folder, description present
docs/design/deliver.md
README.md              # what mstack is, credits
.gitignore             # inspiration/
```

Frontmatter is `name` and `description` only. The exception is `deliver`, which also sets `disable-model-invocation: true` so that only I can start it.

## Decisions

- Crosscheck runs **before** the PR opens, so the PR has no review churn and bots run on code that has already been reviewed. (confirmed)
- If no other provider is reachable, crosscheck runs with only the author's own model (a fresh reviewer) and says so in the PR. `/deliver` then **stops at ready instead of merging**, because a review by the same model is weaker. (confirmed)
- The crosscheck panel is 3 providers, including the author's own. (decided by the owner)
- Reviewer scores (0-10) are reported only. They never decide stopping or merging. (decided by the owner)
- Harness: just for me, no per-harness adapters. `link.sh` covers Claude Code and `~/.agents/skills`. (confirmed)
- `pr-wait` is written from scratch, using tstack's interface as the model. It has `green` and `any-change` only. (built)
- PR template keeps reviewer model names in the Verification and Crosscheck fields (decided by the owner).
- Reviewer models are pinned in `skills/crosscheck/reviewers.md` (Codex `gpt-6.2-sol` high, Gemini `gemini-4-neon` high). Agents never pick a stronger model on their own: a run picked `gpt-6.2-astra` and used up the OpenAI quota. (decided by the owner)
- The independent checker goes to the Google model first. OpenAI gets it only as a fallback, for example when Gemini is out of quota. In December 2026 checkers went to Sol about twice as often as to Gemini and made up 42% of Sol usage on a ChatGPT Plus plan. Crosscheck still uses both every round. (decided by the owner)

## Filled in during build

- Ready mode is set by the first argument word `ready`.
- The run slug is a short task name in lowercase with dashes.
- `NOT VERIFIED` is retried 3 times, then the unverified path is taken. `INCONCLUSIVE` goes straight to the unverified path.
- An independent check finding still open after cycle 2 makes the verdict `NOT VERIFIED`.
- Later crosscheck rounds get the new diff plus the ledger.
- Disputes: each side replies twice.
- The PR template has the sections Problem, Change, Verification, Crosscheck, and an optional Disputed section.
- The PR template names reviewer models, only inside the Verification and Crosscheck fields (kept, see Decisions).

## Learned from first run

- A merge that triggers a production deploy counts as touching production. `/deliver` stops at ready with `needs your decision: merge deploys to production (<workflow file>)`.
- The PR template's `## Verification` block is copied from `verify-changes`, which is the single source. It now has the `Type` and `Lowered bars` lines.
- A check that is red on the base blocks only if it is required or the PR makes it worse. Otherwise the PR body says so in one line at the top.
- The run log has one `Current step` line near the top, updated in place. Other sections are one heading each and are appended to.

## Learned from second run

- "None in changed files" was too strict for repo-wide changes such as a format sweep. The base-red rule now compares failure lists from full runs, keeping duplicates: every branch failure must appear in the base list at least as often.
- A CI check skipped because it needs a red-on-base check is treated like that check, backed by a local run on the base and the branch.
- Runs left worktrees and temp folders behind, and the checker wrote evidence to a separate run folder. The run log now has a Worktrees heading, the report step removes only what the run recorded making, and checker evidence goes in `verify/cycle-<n>/`.
- Review of these fixes (Gemini 4 Neon) found that the gate failed open. Now: if required checks can't be read, every check counts as required; a required check that is red on the base stops the run as blocked; a flaky check can't use the base-red exception.

## Learned from the deliver-prd test run

- Every reviewer and checker got its own T3 worktree and none were removed: one repo reached 64. Reviewers now run in the author's checkout (`isolation: "shared"`) and the author does not touch it during a round. The checker keeps its own worktree, and the caller removes it once the result is saved. The reviewer model was also left to the agent, and a run picked an expensive one; models are now pinned in `skills/crosscheck/reviewers.md`.

## Open questions

None right now.

## Credits

Ideas from tstack (Theo), mattpocock/skills, addyosmani/agent-skills, and pstack and cursor-team-kit (Cursor plugins). No text is copied.
