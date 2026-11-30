# Design: deliver-prd

Status: built, untested. Where this document and the skills differ, the skills win.

## Goal

I give the agent one or more PRDs. We agree on the task list once, then I walk away. The agent works through the tasks one at a time. Each task goes through `deliver`, so every task gets a verified, crosschecked PR, merged when its gate passes. It keeps going when a task blocks, as long as other tasks don't depend on it. At the end I get one report: what merged, what is waiting on me, and how much of each PRD is done.

## Why

`deliver` takes one task, written by me, all the way to merged. A PRD is many tasks with an order between them. Running them by hand means I come back after each one to start the next. The missing parts are:

- splitting a PRD into tasks small enough for `deliver`, each with a success check
- an order: a task starts only once the tasks it needs are merged
- what to do when the PRD is unclear and nobody is there to ask
- a progress file, so a long run survives a crash, a compaction or a killed session
- one report that maps every PRD requirement to a task and its result

## Pieces

| Piece | What it does |
|---|---|
| `skills/deliver-prd/SKILL.md` | New, user-invoked: `/deliver-prd <prd files...>`. Plans the tasks with me, then runs them unattended. |
| `deliver` (changed) | Can be started by `deliver-prd` for a task it planned. Uses a success check given in the brief, and can resume from its run log. |
| `verify-changes`, `crosscheck` | Unchanged. `deliver` uses them as today. |
| `tdd`, `domain-modeling`, `project-map` | Not in mstack. Used when present (see Helpers). |

## Modes

- `/deliver-prd <prd files...>`: intake and planning with me, then the unattended run.
- `/deliver-prd resume [<run>]`: continue a stopped run from its progress file. Resume:
  1. Check that `log.md` has the line `Approved: yes <date>`, that in T3 the log has `T3 threads: yes` (`no`, or a missing line, fails the check), and that every approved row has a brief. If any check fails, go back to the checkpoint. No task starts while the plan is not approved.
  2. Reattach to every `running` task that has a recorded session or thread id (wait on it again, or stop it), before any new task starts. A `running` task with no recorded id is looked up by its launch key. Never start a second session for a task that has a live one. In a new T3 coordinator thread, also for each `running` task: read its run log and live status first. Delete the old watchdog schedule by its recorded id, in every case. Only for a task that is alive and not `reported`: set a new schedule bound to the current thread, write the new coordinator `threadId` into its brief, and `t3_thread_send` the task thread the new `threadId`. `Launched` is updated on every resume and relaunch.
  3. Reread the PR state of every task that has a PR. A PR I merged sets its task to `merged`. Set each `running` task to the state its run log and PR show.
  4. Unpark the tasks whose items I answered. Only an answer that accepts a new or changed check approves it (approved `yes`, mode `merge`). An edited check counts as approved as edited. Unparking sets a task to `todo`. A `ready` task whose check I accepted is rerun in merge mode on its existing PR: same worktree and run log, attempt and launch key raised, the brief's resume line says to continue at step 8 (the merge gate), and the log's `Current step` is set to 8 before launch. Each unparked task starts a new attempt: the answer goes into its brief (and into an ADR the brief lists, if it is a decision), the attempt number is raised, it gets a fresh run-log path and a new launch key, the brief's `Resume:` line is `no`, `Worktree` and `PR` are cleared, `Resumes` is reset to 0, and only a log from the current attempt counts.
  5. Work out again which tasks can run.

## Flow

1. **Intake** (I'm here). Read the PRDs, the repo, existing ADRs and glossary, and CI. Check up front the three things that would stall every task, and say so now, not after the first task:
   - **Production deploy:** if merging into the base deploys to production, every task stops at ready, so the run can only do tasks that don't depend on an unmerged one.
   - **Crosscheck reach:** if no other provider is reachable, every task's review is same-model, so every task stops at ready.
   - **Red base:** if a required check is already red on the base, every task ends blocked.
2. **Plan** (I'm here). Split the PRDs into tasks. Each task is a vertical slice that `deliver` can finish in one PR. Each has an id, a title, the PRD requirements it covers, a success check in `deliver`'s form, the tasks it depends on, and notes. Write a coverage table: every PRD requirement maps to one or more tasks, or to "out of scope" with a reason. Decisions that shape several tasks get an ADR draft now.
3. **Checkpoint** (I'm here). Show the task list, each success check, the dependencies, the coverage table, the three intake results and the open questions, with a default for each. I approve once, with the question tool the harness provides. I also set the per-task time limit (default 4 hours). My changes go in before the run starts. After I approve, the skill marks each task row approved and writes every task's brief, and checks that each approved task has one with its approved check. Only then it writes `Approved: yes <date>` to `log.md` (in T3, with `T3 threads: yes` on the same line, only after an explicit yes; on a no it writes `T3 threads: no` and stops), so each approved check is on disk before the run starts. After this, nobody is there to ask.
4. **Run.** Repeat until a stop condition (see Stopping):
   1. Pick the first task that is `todo` and whose dependencies are all `merged`.
   2. Write the task as `running`, with a launch record and a launch key, before starting its session (see Task sessions). In the same update it clears the session or thread id and the watchdog schedule id to `none yet`. Then it records the thread or session id once it is known, after every launch and relaunch.
   3. Wait until the task ends: its `deliver` run log says `Current step: reported`. It is one session, unless that session dies and is resumed (see Task sessions).
   4. Read the run log and the PR state. Set the task's status from its `Result:` line (see Task states). Update the progress file.
   5. Revisit the later tasks with what this one taught (see Replanning).
   6. If `project-map` is there, refresh the map after each merged task.
5. **Report.** See Report.

## Task sessions

Each task runs all of `deliver` in its own top-level session, never an in-process subagent. A subagent could start the checker and crosscheck (Claude Code allows three levels of subagents). But only a top-level session can wait on a PR the normal way, and a separate session keeps each task's context apart from the coordinator's and can be resumed. The coordinator keeps only the progress file and each task's run log, so its context stays small however long the run is.

The contract between the coordinator and a task is the task's `deliver` run log (its `Current step` line) plus the PR state. It is not the session's last message. A session that dies is resumed from its run log. At most 2 resumes per task, counted in `tasks.md`. After that, the task is `blocked`. A resumed session runs in the task's recorded worktree, so it continues the dead session's branch. If the dead session wrote no run log, the resumed session starts intake there with the approved brief, and does not try to continue a step.

**Launch key.** Before a launch, the coordinator writes a key in `tasks.md`: `prd-<slug>-<id>-a<attempt>`. In T3 it is the `clientRequestId` and the thread title. In the CLI it is `--name`. On resume, a `running` task with no recorded id is looked up by its key, in `t3_thread_list` or `claude agents --json --all`. If found, the coordinator reattaches. If not, it treats the task as not launched and launches with the same key. It never launches a second session while the key finds a live one. Every T3 relaunch gets a new key with the attempt number raised, including a resume after a death, because the same key is the same launch. A resume after a death keeps the same run-log path. Only an answered park gets a fresh log.

**Time limit.** Each task has a time limit, 4 hours unless the checkpoint changed it. The T3 watchdog and the CLI poll use it.

**How the session starts `deliver`.** The prompt holds only paths, single-quoted in the shell, never the brief's content: `/deliver` (`/deliver ready` for a ready-mode task; `$deliver` in T3), then `Read the brief at <brief path> and follow it. If the deliver skill did not load, first read and follow <deliver SKILL.md path>.` Claude Code expands a user-invoked skill named at the start of a prompt. The docs don't say whether that holds for a skill with `disable-model-invocation`, so the prompt and the brief both give the absolute path of the installed `deliver` skill's `SKILL.md` as a fallback. The coordinator finds the path at intake by resolving the `deliver` link in `~/.claude/skills` or `~/.agents/skills`. The target repo doesn't contain it.

**In T3 Code.**
- Start each task with `t3_thread_launch`, as a top-level thread in a new worktree from the latest default branch (`workspaceStrategy: worktree`, `baseRef: origin/<default>`, `startFromOrigin: true`, `runtimeMode: "full-access"`, so the thread never waits on a tool approval), since earlier tasks have merged. A resumed task launches with `workspaceStrategy: {type: "existing_worktree", worktreePath}` and the recorded path. T3 makes new top-level threads only when the user asks, so the checkpoint asks once: "Start one thread per task?"
- The thread runs all of `deliver`, including its own `watch_pull_request`. `deliver` needs no special rule for this.
- The brief gives the coordinator's `threadId`. The task thread's last action is `t3_thread_send` to it: `task <id> reported`.
- The coordinator waits with `t3_thread_wait`. On a timeout with `next`, it ends its turn and is woken when the thread finishes. If the wait returns and the log doesn't say `reported`, the coordinator checks the thread's status in `t3_thread_list` and the log's `Current step`. It is a death, at any step, if the status is anything other than preparing, queued, starting, running or waiting (so idle, completed, interrupted, failed, cancelled or rolled_back), and the coordinator resumes it in its recorded worktree. A live `until: "merged"` watch keeps the thread working, so a live thread is waiting between PR events: the coordinator ends its turn and waits for the send or the watchdog.
- Watchdog (the time-limit stop): when a task starts, the coordinator sets a one-time `schedule_task` bound to its own thread, at the task's time limit. Its prompt names the task id and the launch key. If it fires and the task hasn't reported, it calls `unwatch_pull_request` with the task's `threadId`, then `t3_thread_interrupt` with `stop: true`, then turns off auto-merge on the PR if it is on. It confirms the run has stopped with `t3_thread_wait` on the thread, since an interrupt can return early, calls `unwatch_pull_request` again (a watch can register between the first unwatch and the interrupt), and rereads the PR. If the PR merged, the task is `merged`. Only then it reads the run log, sets the task's state, and moves on. An interrupt has no effect on an idle thread, and a PR event would wake it. It removes the schedule when the task ends.
- The coordinator records each task's worktree path. After the task merges, it removes that worktree, and only that one.

**In the Claude Code CLI.**
- Before each launch, the coordinator fetches and updates the default branch. It starts each task with `claude --bg -w <launch key> --name <launch key> --dangerously-skip-permissions '<prompt>'`, in its own worktree, named by the launch key so attempts do not collide, from the updated default branch (the prompt is positional; `--bg` can't be combined with `-p`). Without a flag that lets it run unattended, the session stops at "Needs input" and waits forever. The coordinator records the worktree and removes it after the task merges, as in T3.
- The session runs all of `deliver`, including `pr-wait` under Monitor. A Monitor watch lasts at most 30 minutes, so it restarts.
- The CLI side never stalls silently. The coordinator runs a small poll command under Monitor, restarted every 30 minutes. It checks the session's state (`claude agents --json --all`: `working`, `blocked`, `done`, `failed`, `stopped`), the task's run log, and the time since launch. It reports when the state becomes `blocked`, `done`, `failed` or `stopped`, when the log reaches `Current step: reported`, or when the time limit is passed. At the limit it writes the stop and its reason to `log.md`, then runs `claude stop <id>`. After the stop it turns off auto-merge on the PR if it is on, rereads the PR, and sets the state to `merged`, `ready` or `blocked`.
- The coordinator also subscribes with `SendMessage` and `notify_when_idle` (it fires once, when a session finishes a turn). An idle notice isn't proof that the task is done. On each one, the coordinator reads the log and checks `claude agents --json --all`, and subscribes again if the log doesn't say `reported` and the session is not a death. `claude logs <id>` gives the session's output.
- State `blocked` (waiting on input): the coordinator writes the stop and its reason to `log.md`, runs `claude stop <id>`, reads `claude logs <id>`, and marks the task `blocked` with the reason. If the session was asking a hard-to-undo question, it marks the task `parked` instead.
- State `done`, `failed` or `stopped` with a log that doesn't say `reported`, when the coordinator didn't cause the stop, is a death if the log is before step 7, or the log is at step 7 or later and hasn't changed for 60 minutes. Otherwise the session may be waiting for its pr-wait Monitor to wake it, so the coordinator checks again on the next poll. For a death it resumes with `claude --resume <id> --bg --dangerously-skip-permissions '<prompt>'`, without `-w`, because the session keeps its worktree, and updates `Launched`. If the launch fails (a non-zero exit, or the session doesn't show in `claude agents`), that counts as one resume. After 2 resumes the task is `blocked`.
- A stop the coordinator caused (time limit or blocked) is final, not a death. It sets the state from the PR and the log (`ready` or `blocked`) and doesn't resume. Each such stop is recorded in `log.md` before `claude stop` runs, and resume counts a stop recorded there as caused by the coordinator.
- Background sessions are a research preview in Claude Code.

**In Codex.** `codex exec` runs a task as one long command. It has no notification, so the coordinator waits on the command itself. Untested.

## Task brief

`briefs/<id>.md` in the progress folder. All briefs are written at the checkpoint, and updated at each replan. A brief holds:
- The mode, merge (or `ready` for a task whose check wasn't approved at the checkpoint), and the absolute path of the installed `deliver` skill, as a fallback.
- The task text, out of scope, and the approved success check. The success check is fixed: `deliver` uses it as its intake check and can't weaken it.
- The PRD excerpt for the requirements this task covers, and the ADRs that apply.
- The run-log slug to use, and the absolute path of the log, so the coordinator can find it. `deliver` uses the path as given.
- The resume line: "Resume the run at this slug. Read its log first." for a resumed session, with "continue at step 8 (the merge gate)" added for a `ready` task rerun in merge mode.
- The coordinator's `threadId` (T3), and the line telling the task thread to `t3_thread_send` `task <id> reported` as its last action.
- The no-questions rule: nobody answers questions, so the session never uses the question tool. Where `deliver` says to ask, it takes `deliver`'s safe path and puts the question at the top of its report.
- The prompt's fallback line: if the deliver skill didn't load, read and follow its `SKILL.md`.
- Explicit permission to start subagents and `delegate_task` children for `deliver`'s checker and crosscheck.
- The unclear-points rule below, and the helpers to use when present.

## Unclear points

Nobody is there to ask after the checkpoint.

- **Easy to undo** (naming, a local structure, an internal default, a UI detail the PRD doesn't fix): decide, and write an ADR with the status `accepted (decided unattended; the owner may reverse it)`. The ADR goes in that task's PR, so it is reviewed and merged with the code. The report lists it.
- **Hard to undo** (data model or migration, a public API or file format, a new paid service or dependency, auth, security, deleting data): park the task. Write the question in `needs-your-call.md` with the options and a recommended one. Only that task parks. Its dependents stay `todo`. Independent tasks go on.

A task session that finds a hard-to-undo question stops before building and reports it. The coordinator parks the task.

## Task states

`todo`, `running`, `merged`, `ready` (stopped at ready: a production deploy, a same-model review, or a dispute), `draft` (unverified or inconclusive), `blocked`, `parked` (waiting on me).

The coordinator maps the `Result:` line in the task's run log to a state:

| `Result:` | Task state |
|---|---|
| `merged <sha>` | `merged` |
| `ready <reason>` | `ready` |
| `draft <reason>` | `draft` |
| `blocked <item>` | `blocked` |
| `park <question>` | `parked` |

Whether a task can run is always worked out from the current states of its dependencies: it is runnable when it is `todo` and every dependency is `merged`. Independent tasks go on.

## Replanning

After each task, the coordinator may improve the later tasks: correct a brief or add a task the work showed was missing.

Only success checks I approved at the checkpoint can lead to an unattended merge. So:
- A new task, or any task whose check changed, runs in ready mode (`/deliver ready`), so it never merges unattended. Tasks that depend on it wait. The report lists it, with its check, under Needs your call.

It may not drop a PRD requirement, move one to "out of scope", or weaken an approved success check. Those are lowered bars. They go in `needs-your-call.md` and are never done silently.

The coordinator never splits a task unattended. If a task turns out too big, it writes it in `needs-your-call.md` with a proposed split. The task stays as it is, or parks if it can't go on.

## Stopping

The run stops when:
- no task is runnable: all are done, or the rest wait on parked, blocked or ready tasks
- 2 tasks in a row end as `draft` or `blocked`, since something is likely wrong with the plan or the repo
- an optional task or time limit set at the checkpoint is reached

It always ends with the report. `/deliver-prd resume` continues later, after I answer the open calls.

## Helpers

Each is used when present, never required. The skill always writes its own progress file.
- **`tdd`**: the brief tells the task session to use it for the build step. `deliver` already requires a failing test before the fix.
- **`domain-modeling`**: ADRs and the glossary follow its format and location. Without it, ADRs go in `docs/adr/NNNN-<slug>.md` with Context, Decision, Status and Consequences.
- **`project-map`**: refresh after each merged task, and put `needs-your-call.md` items in its "Needs your call" panel.

## Progress folder

`~/.local/state/mstack/runs/<repo>/prd-<slug>/`, outside the repo, like `deliver`'s run log.
- `log.md`: one `Current step:` line, updated in place, then the decisions and events, appended.
- `tasks.md`: one row per task, with all that resume needs: id, title, requirements, dependencies, mode, approved (yes or no), status, PR link, run-log path, worktree, session or thread id, watchdog schedule id, launch time, launch key, and resumes (a count, at most 2). Kept current at each replan.
- `coverage.md`: PRD requirement to tasks and status.
- `needs-your-call.md`: open questions, each with options and a recommended one.
- `briefs/<id>.md`: each task's brief.

## Report

- Tasks: status, PR link and merge commit for each.
- Coverage: every PRD requirement with its status. Requirements not done come first.
- Needs your call: parked tasks and their questions, `ready` tasks and why they stopped, new or changed tasks that run in ready mode with their checks, and lowered bars the run proposes.
- Decided unattended: each ADR, with a link.
- Stop reason.
- Leftovers: worktrees and sessions the run didn't clean up, or "none".

## Authority

The same as `deliver`, per task. Also:
- The coordinator never merges itself. Only `deliver`'s merge gate merges.
- Never edit the PRDs.
- Never push to the default branch.

## Changes to deliver

- **Started by deliver-prd.** `deliver` may be started by `deliver-prd` for a task it planned and I approved at the checkpoint. The `deliver.md` line that says only I start it gets updated.
- **Given success check.** When the brief gives a success check, intake uses it as is.
- **Resume from the run log.** A new session can pick up a run at its `Current step`, when the first session died.
- **Run-log path.** The brief gives the absolute path of the run log, and `deliver` uses it as given.
- **No questions.** Under a `deliver-prd` brief, `deliver` never asks. Where it would ask, it takes the safe path and puts the question at the top of its report.
- **Ready mode.** The brief's mode line sets `/deliver ready` for tasks whose check wasn't approved.
- **Branch heading.** The run log has a `Branch` heading, filled in when the branch is created, so a resumed session can find it.
- **Waiting in T3.** `deliver` calls `watch_pull_request` with `until: "merged"`, so the thread stays working through bots and the merge gate.
- **Report in the run log.** `deliver` writes its report into `log.md` under a `Report` heading, plus one line `Result: merged <sha> | ready <reason> | draft <reason> | blocked <item> | park <question>`, before it sets `Current step: reported`. A hard-to-undo stop uses `Result: park`, with the question, its options and a recommended one in the report.

## Testing

Run it on a small PRD in a scratch repo that has CI:
- 3 or 4 tasks, one depending on another
- one point that is unclear but easy to undo, which should get an ADR
- one point that is hard to undo, which should park its task

Check that:
- the checkpoint shows tasks, checks, dependencies, coverage and the three intake results
- a task added during the run opens in ready mode and doesn't merge
- tasks merge in dependency order
- the ADR is in its task's PR
- the parked task and its dependents wait, and the others merge
- killing the coordinator mid-run and running `/deliver-prd resume` picks up where it stopped
- the coverage table in the report is complete

Run it once under T3 and once from the Claude Code CLI.

## Decisions

- Each task runs in its own top-level session, not an in-process subagent (owner's call).
- Merge each task when its gate passes. When a merge would deploy to production, stop at ready, and dependent tasks wait (owner's call).
- Unclear and easy to undo: decide and write an ADR. Hard to undo: park the task and go on with independent ones (owner's call).
- One task at a time in v1. Parallel runs later, if a real run shows it's worth it (owner's call).
- I confirm the task list and the success checks once, before the unattended part (owner's call).
- Under T3, each task is its own top-level thread that runs all of `deliver` and watches its own PR. I approve one thread per task at the checkpoint (owner's call; replaces "coordinator watches, resumes children", after the docs showed top-level threads can watch).

## Open questions

Defaults are in place; each can change after the first test.
- Name: `deliver-prd`.
- Stop after 2 tasks in a row end as `draft` or `blocked`.
- Which permission mode a `claude --bg` task session gets. The skill uses `--dangerously-skip-permissions`, which the docs say carries over to a `--bg` session. Check in the first test that the flag carries over.
- Under T3: whether `$deliver` at the start of a `t3_thread_launch` message loads the skill, or the thread falls back to the path. Check in the first test.
- Whether a `claude --bg` session keeps the Agent tool. The docs leave it out of the tools for background *subagents*. A `--bg` session is a main session, so it should keep it. Check in the first test.
- Whether `claude --resume <id> --bg` works. Check in the first test.
- Under T3: that the one-time `schedule_task` watchdog wakes the coordinator, and that `t3_thread_wait` wakes it when a task thread finishes. Check in the first test.

## Credits

Looping an agent over a PRD with a progress file follows Geoffrey Huntley's "Ralph" loop. No text is copied.
