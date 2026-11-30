---
name: deliver-prd
description: Plan one or more PRDs into tasks with the user once, then run each task through deliver unattended, and report what merged and what waits on the user.
disable-model-invocation: true
argument-hint: "<prd files...> | resume [run]"
---

You turn PRDs into merged PRs. First you plan the tasks with the user, once. Then the user leaves, and you run each task through `deliver`, one at a time. At the end you write one report.

The user is present for intake, plan and checkpoint. You may ask questions there. Use the question tool the harness provides. In Codex under T3, `request_user_input` exists only in Plan mode. After the checkpoint nobody answers. Follow Unclear points.

## Authority

Same as `deliver`, for each task. Also:

- Never merge yourself. Only `deliver`'s merge gate merges.
- Never edit the PRDs.
- Never push to the default branch.
- Never weaken an approved success check, drop a PRD requirement, or move one to "out of scope" without the user (see Replanning).

## Modes

- `/deliver-prd <prd files...>`: intake and planning with the user, then the unattended run.
- `/deliver-prd resume [<run>]`: continue a stopped run from its progress file. Without `<run>`, list the runs for this repo under `~/.local/state/mstack/runs/<repo>/prd-*/` and ask which one. Read `log.md`, `tasks.md` and `needs-your-call.md`. Then:
  1. Check that `log.md` has the line `Approved: yes <date>`, that in T3 Code the log has `T3 threads: yes` (`no`, or a missing line, fails the check), and that every approved row in `tasks.md` has a brief. If any check fails, go back to the checkpoint. Start no task while the plan is not approved.
  2. Reattach to every `running` task that has a recorded session or thread id: wait on it again, or stop it (see Task sessions). A `running` task with no recorded id: look up its launch key (see Task sessions). Do this before any new task starts. Never start a second session for a task that has a live one. In a new T3 coordinator thread, also do this for each `running` task. First read its run log and its live status. Delete the old watchdog schedule by its recorded id, in every case. Only for a task that is alive and whose log does not say `reported`: set a new schedule bound to the current thread, write the new coordinator `threadId` into its brief, and `t3_thread_send` the task thread the new `threadId` to report to. Update `Launched` on every resume and relaunch.
  3. Reread the PR state of every task that has a PR (ready, draft, blocked, running). A PR the user merged sets its task to `merged`. Set each `running` task to the state its run log and PR show.
  4. Unpark the tasks whose items are answered in `needs-your-call.md`. Only an answer that accepts a new or changed check approves it: then set approved `yes` and mode `merge` in `tasks.md` and the brief. An edited check counts as approved as edited. Unparking sets the task to `todo`. A `ready` task whose check the user accepted is not unparked. Rerun it in merge mode on its existing PR: same worktree and same run log, raise the attempt and the launch key, set the brief's resume line to continue at step 8 (the merge gate), and set the log's `Current step` to 8 before launching. Each unparked task starts a new attempt:
     - write the answer into its brief. If the answer is a decision, also write it in an ADR that the brief lists.
     - raise the attempt number
     - give it a fresh run-log path and a new launch key
     - set the brief's `Resume:` line to `no`, clear `Worktree` and `PR`, and reset `Resumes` to 0
     - only a run log from the current attempt counts
  5. Work out again which tasks can run, then go on at Flow step 4.

## Progress folder

`~/.local/state/mstack/runs/<repo>/prd-<slug>/`, outside the repo. Make `<slug>` a short name in lowercase with dashes. Build the files from the templates in this skill's directory. Copy each one, then fill every placeholder. Every slot is written `{{fill: ...}}`. No `{{fill:` may be left in a written file. Check with `grep -rn '{{fill:' <progress folder>` and fix every hit.

- `log.md`: one `Current step:` line near the top, updated in place, then decisions and events, appended. Never add a second `Current step` line.
- `tasks.md`: one row per task, with everything resume needs (`templates/tasks.md`): id, title, requirements, depends on, mode, approved, status, PR, run-log path, worktree, session or thread id, watchdog schedule id, launch time, launch key, and resumes (a count, at most 2). Keep it current at each replan.
- `coverage.md`: each PRD requirement, its tasks and its status (`templates/coverage.md`).
- `needs-your-call.md`: open questions, each with options and a recommended one (`templates/needs-your-call.md`).
- `briefs/<id>.md`: each task's brief (`templates/brief.md`). All are written at the checkpoint, so the approved check of every task is on disk before the run starts.

Update the files after every step. The progress file and each task's run log are all you keep: a crash, a compaction or a killed session must lose nothing.

## Flow

Each step ends with a condition. Do not move on until it is true.

1. **Intake** (the user is here). Read the PRDs, the repo, existing ADRs and the glossary, and CI. Find the path of the installed `deliver` skill: resolve the `deliver` link in `~/.claude/skills` or `~/.agents/skills` to its `SKILL.md`. Check these three things now, because each would stall every task:
   - **Production deploy.** If a merge into the base branch triggers a production deploy (look in `.github/workflows/*` and similar), every task stops at ready. The run can only do tasks that don't depend on an unmerged one.
   - **Crosscheck reach.** If no provider other than your own is reachable, every task's review is same-model, so every task stops at ready.
   - **Red base.** If a required check is already red on the base branch, every task ends blocked.

   Done when the three results are written in `log.md`, the `deliver` path is known, and the progress folder exists.
2. **Plan** (the user is here). Split the PRDs into tasks. Each task is a vertical slice that `deliver` can finish in one PR. Give each task:
   - an id and a title
   - the PRD requirements it covers
   - a success check in `deliver`'s form: a claim that can be shown false, naming the condition, how it is checked, the threshold, and where
   - the tasks it depends on
   - notes

   Write the coverage table: every PRD requirement maps to one or more tasks, or to "out of scope" with a reason. Draft an ADR now for each decision that shapes several tasks.
   Done when `tasks.md` and `coverage.md` are written and every requirement is covered or marked out of scope.
3. **Checkpoint** (the user is here). Show the task list, each success check, the dependencies, the coverage table, the three intake results, and the open questions, each with a default. Ask for approval of the plan with the question tool. In T3 Code, ask in the same call: "Start one thread per task?" Also ask for the per-task time limit (default 4 hours) and an optional task limit or time limit for the run. Put the changes the user asks for into the files before the run starts. After this, nobody is there to ask.
   After the user approves, mark each task row approved and write every task's brief. Check that each approved task has a brief with its approved check. Only then write the line `Approved: yes <date>` in `log.md`, and write the per-task time limit there too. In T3 Code, add `T3 threads: yes` to that same line, only after an explicit yes to the thread question.
   Done when the user approved the plan, the approved line is in `log.md`, the files and briefs match the plan, and (in T3 Code) the user said yes to one thread per task. If the user said no in T3 Code, write `T3 threads: no` in `log.md`, stop, and say that the run cannot go on.
4. **Run.** Repeat until a stop condition (see Stopping):
   1. Pick the first task that is `todo` and whose dependencies are all `merged`.
   2. Write the task as `running` in `tasks.md`, with a launch record (the time and the mode) and a launch key, before you start its session. The launch key is `prd-<slug>-<id>-a<attempt>`. In the same update, clear `Session or thread id` and `Watchdog schedule id` to `none yet`. Then start the session (see Task sessions) and record its thread or session id once it is known, after every launch and relaunch.
   3. Wait until the task ends: its `deliver` run log says `Current step: reported`. If its session dies first, resume it (see Task sessions).
   4. Read the run log and the PR state. Set the task's status from its `Result:` line (see Task states). Update `tasks.md`, `coverage.md` and `log.md`.
   5. Revisit the later tasks with what this one taught (see Replanning).
   6. If `project-map` is present, refresh the map after each merged task.

   Done when a stop condition holds.
5. **Report.** Write the report (see Report) and put it in `log.md`. Set the log's current step to `reported`.
   Done when the report is shown and `Current step: reported`.

## Task sessions

Each task runs all of `deliver` in its own top-level session. Never use an in-process subagent for it. The coordinator (you) keeps only the progress folder and each task's run log.

The contract between you and a task is its `deliver` run log (the `Current step` line) plus the PR state. It is not the session's last message.

A session that dies is resumed, and the resumed session reads the run log (see `deliver`, Run log). Resume at most 2 times per task, and count them in `tasks.md`. After that the task is `blocked`. A resumed session runs in the task's recorded worktree, so it continues the dead session's branch. The brief for it carries the resume line. If the dead session wrote no run log, the resumed session starts intake in the recorded worktree with the approved brief. It does not try to continue a step.

**Launch key.** The key is written in `tasks.md` before the launch. In T3 Code it is the `clientRequestId` and the thread title. In the CLI it is the `--name`. On resume, a `running` task with no recorded id is looked up by its key, in `t3_thread_list` or in `claude agents --json --all`. If found, reattach to it. If not found, treat it as not launched and launch with the same key. Never launch a second session while the key finds a live one. Every T3 relaunch gets a new key with the attempt number raised, including a resume after a death, because the same key is the same launch. A resume after a death keeps the same run-log path. Only an answered park gets a fresh log.

**Time limit.** Each task has a time limit, 4 hours unless the checkpoint changed it. The T3 watchdog and the CLI poll use it.

**How a session starts `deliver`.** The prompt holds only paths, single-quoted in the shell, never the brief's content:

`/deliver` (`/deliver ready` for a task in ready mode; `$deliver` in T3 Code), then: `Read the brief at <brief path> and follow it. If the deliver skill did not load, first read and follow <deliver SKILL.md path>.`

The brief repeats the fallback.

### In T3 Code

- Start each task with `t3_thread_launch`, as a top-level thread in a new worktree from the latest default branch: `workspaceStrategy: worktree`, `baseRef: origin/<default>`, `startFromOrigin: true`, `runtimeMode: "full-access"` (so the thread never waits on a tool approval). Earlier tasks have merged, so the base is current. To resume a dead thread, launch with `workspaceStrategy: {type: "existing_worktree", worktreePath}` and the recorded path.
- The brief gives your own `threadId`. The task thread's last action is `t3_thread_send` to you: `task <id> reported`.
- The thread runs all of `deliver`, including its own `watch_pull_request`.
- Wait with `t3_thread_wait`. On a timeout with `next`, end your turn. T3 wakes you when the thread finishes. If `t3_thread_wait` returns and the log does not say `reported`, check the thread's status in `t3_thread_list` and the log's `Current step`. It is a death, at any step, if the status is anything other than preparing, queued, starting, running or waiting. That covers idle, completed, interrupted, failed, cancelled and rolled_back. Resume it in its recorded worktree. A live `until: "merged"` watch keeps the thread working, so a live thread is waiting between PR events: end your turn and wait for the send or the watchdog.
- Watchdog: when a task starts, set a one-time `schedule_task` bound to your own thread, at the task's time limit. Its prompt names the task id and the launch key. Record its id in `tasks.md`. If it fires and the task has not reported:
  1. call `unwatch_pull_request` with the task's `threadId`
  2. call `t3_thread_interrupt` with `stop: true`
  3. turn off auto-merge on its PR, if it is on
  4. call `t3_thread_wait` on the thread, to confirm the run has stopped (the interrupt can return before it has)
  5. call `unwatch_pull_request` again for the thread (a watch can register between the first unwatch and the interrupt)
  6. reread the PR. If it merged, the task is `merged`.

  Only then read the run log, set the task's state (`merged`, `ready` or `blocked`), and move on. Why: an interrupt has no effect on an idle thread, and a PR event would wake it. Remove the schedule when the task ends.
- Record each task's worktree path in `tasks.md`. After the task merges, remove that worktree, and only that one.

### In the Claude Code CLI

- Before each launch, fetch and update the default branch. Give each task its own worktree from it, named by the launch key so attempts do not collide: `claude --bg -w <launch key> --name <launch key> --dangerously-skip-permissions '<prompt>'` (the prompt is positional; `--bg` cannot be combined with `-p`; see How a session starts `deliver` for the prompt). Without a flag that runs unattended, the session stops at "Needs input" and waits forever. Record the worktree in `tasks.md`. After the task merges, remove it, as in T3 Code.
- The session runs all of `deliver`, including `pr-wait` under Monitor. A Monitor watch lasts at most 30 minutes, so it restarts.
- The coordinator never stalls silently. Run a small poll command under Monitor, restarted every 30 minutes. It checks the session's state (`claude agents --json --all`: `working`, `blocked`, `done`, `failed`, `stopped`), the task's run log, and the time since launch. It reports when:
  - the session's state becomes `blocked`, `done`, `failed` or `stopped`
  - the log reaches `Current step: reported`
  - the time limit is passed. Then write the stop and its reason to `log.md`, and run `claude stop <id>`. After the stop, turn off auto-merge on the PR if it is on, reread the PR, and set the state to `merged`, `ready` or `blocked`.
- Also subscribe with `SendMessage` and `notify_when_idle` (it fires once, when a session finishes a turn). An idle notice is not proof that the task is done. On each one, read the log and check `claude agents --json --all`. If the log does not say `reported` and the session is not a death (see below), subscribe again.
- When the session's state is:
  - `blocked` (waiting on input): write the stop and its reason to `log.md`, run `claude stop <id>`, read `claude logs <id>`, and mark the task `blocked` with the reason. If the session was asking a hard-to-undo question, mark it `parked` instead.
  - `done`, `failed` or `stopped`, with a log that does not say `reported`, when you did not cause the stop, is a death if the log is before step 7, or the log is at step 7 or later and has not changed for 60 minutes. Otherwise the session may be waiting for its pr-wait Monitor to wake it: check again on the next poll. For a death, resume it: `claude --resume <id> --bg --dangerously-skip-permissions '<prompt>'`, with the same prompt as the first launch. Do not use `-w`, because the session keeps its worktree. Update `Launched`. If the launch fails (a non-zero exit, or the session does not show in `claude agents`), count it as one resume. After 2 resumes the task is `blocked`.
  - A stop you caused (the time limit, or `blocked`) is final, not a death. Resume counts a stop recorded in `log.md` as caused by you. Set the state from the PR and the log (`ready` or `blocked`). Do not resume. Record each stop you caused in `log.md`, before you run `claude stop`.
- `claude logs <id>` gives the session's output.
- Background sessions are a research preview.

### In Codex

Run each task with `codex exec`, as one long command. There is no notification, so wait on the command itself. This path is untested.

## Task brief

Write `briefs/<id>.md` from `templates/brief.md`, for every task, at the checkpoint. Update a brief when a replan changes it. It holds:

- the mode (merge, or `ready` for a task whose check the user did not approve at the checkpoint), and the absolute path of the installed `deliver` skill
- the task text, out of scope, and the approved success check. The success check is fixed: `deliver` uses it as its intake check and cannot weaken it.
- the PRD excerpt for the requirements the task covers, and the ADRs that apply
- the run-log slug to use and its absolute path, so you can find the log. `deliver` uses the path as given. Record it in `tasks.md`.
- your own `threadId` (T3 Code), and the line telling the task session to `t3_thread_send` `task <id> reported` as its last action
- explicit permission to start subagents and `delegate_task` children for `deliver`'s checker and crosscheck
- the no-questions rule: nobody answers questions, so the session never uses the question tool. Where `deliver` says to ask, it takes `deliver`'s safe path and puts the question at the top of its report.
- the Unclear points rule, and the helpers to use when present
- for a resumed session: the line "Resume the run at this slug. Read its log first." For a `ready` task rerun in merge mode: "Resume the run at this slug. Read its log first, and continue at step 8 (the merge gate)."

Done when the file has no `{{fill:` left.

## Unclear points

Nobody is there to ask after the checkpoint.

- **Easy to undo** (naming, a local structure, an internal default, a UI detail the PRD does not fix): decide, and write an ADR with the status `accepted (decided unattended; the owner may reverse it)`. The ADR goes in that task's PR, so it is reviewed and merged with the code. The report lists it.
- **Hard to undo** (data model or migration, a public API or file format, a new paid service or dependency, auth, security, deleting data): park the task. Write the question in `needs-your-call.md` with the options and a recommended one. Only that task parks. Its dependents stay `todo`, and independent tasks go on.

A task session that finds a hard-to-undo question stops before building. It writes the report with the question at the top, then `Result: park <question>` and `Current step: reported`. You see the question in the report and park the task.

## Task states

- `todo`
- `running`
- `merged`
- `ready`: stopped at ready, because of a production deploy, a same-model review, or a dispute
- `draft`: unverified or inconclusive
- `blocked`
- `parked`: waiting on the user

Map the task's `Result:` line to a state:

| `Result:` | Task state |
|---|---|
| `merged <sha>` | `merged` |
| `ready <reason>` | `ready` |
| `draft <reason>` | `draft` |
| `blocked <item>` | `blocked` |
| `park <question>` | `parked` (write the question in `needs-your-call.md`) |

Whether a task can run is always worked out from the current states of its dependencies. A task is runnable when it is `todo` and every dependency is `merged`. Independent tasks go on.

## Replanning

After each task you may improve the later tasks: correct a brief or add a task the work showed was missing.

Only success checks the user approved at the checkpoint can lead to an unattended merge. So:

- A new task, or any task whose check changed, runs in ready mode (`/deliver ready`), so it never merges unattended. Tasks that depend on it wait. The report lists it, with its check, under Needs your call.

You may not drop a PRD requirement, move one to "out of scope", or weaken an approved success check. Those are lowered bars. Write each in `needs-your-call.md`. Never do one silently.

Never split a task unattended. If a task turns out too big, write it in `needs-your-call.md` with a proposed split. The task stays as it is, or parks if it cannot go on.

## Stopping

The run stops when:

- no task is runnable: all are done, or the rest wait on parked, blocked or ready tasks
- 2 tasks in a row end as `draft` or `blocked`, since something is likely wrong with the plan or the repo
- the task limit or time limit set at the checkpoint is reached

Always end with the report. The user continues later with `/deliver-prd resume`, after answering the open calls.

## Helpers

Each is used when present and never required. Always write your own progress folder.

- **`tdd`**: the brief tells the task session to use it for the build step. `deliver` already requires a failing test before the fix.
- **`domain-modeling`**: ADRs and the glossary follow its format and location. Without it, ADRs go in `docs/adr/NNNN-<slug>.md` with Context, Decision, Status and Consequences.
- **`project-map`**: refresh the map after each merged task. Put the `needs-your-call.md` items in its "Needs your call" panel.

## Report

Put these in this order:

1. Tasks: status, PR link and merge commit for each.
2. Coverage: every PRD requirement with its status. Requirements not done come first.
3. Needs your call: parked tasks and their questions, `ready` tasks and why they stopped, new or changed tasks that run in ready mode with their checks, and lowered bars the run proposes.
4. Decided unattended: each ADR, with a link.
5. Stop reason.
6. Leftovers: worktrees and sessions the run did not clean up, or "none".

Take the facts from the progress folder and the run logs.
