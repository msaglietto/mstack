# Design: deliver-prd

Status: design, not built. Where this document and the skills differ, the skills win.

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
- `/deliver-prd resume [<run>]`: continue a stopped run from its progress file.

## Flow

1. **Intake** (I'm here). Read the PRDs, the repo, existing ADRs and glossary, and CI. Check up front the three things that would stall every task, and say so now, not after the first task:
   - **Production deploy:** if merging into the base deploys to production, every task stops at ready, so the run can only do tasks that don't depend on an unmerged one.
   - **Crosscheck reach:** if no other provider is reachable, every task's review is same-model, so every task stops at ready.
   - **Red base:** if a required check is already red on the base, every task ends blocked.
2. **Plan** (I'm here). Split the PRDs into tasks. Each task is a vertical slice that `deliver` can finish in one PR. Each has an id, a title, the PRD requirements it covers, a success check in `deliver`'s form, the tasks it depends on, and notes. Write a coverage table: every PRD requirement maps to one or more tasks, or to "out of scope" with a reason. Decisions that shape several tasks get an ADR draft now.
3. **Checkpoint** (I'm here). Show the task list, each success check, the dependencies, the coverage table, the three intake results and the open questions, with a default for each. I approve once, with the question tool. My changes go in before the run starts. After this, nobody is there to ask.
4. **Run.** Repeat until a stop condition (see Stopping):
   1. Pick the first task that is `todo` and whose dependencies are all `merged`.
   2. Write its brief (see Task brief) and start its session (see Task sessions).
   3. Wait until the task ends: its `deliver` run log says `Current step: reported`. It is one session, unless that session dies and is resumed (see Task sessions).
   4. Read the run log and the PR state. Set the task's status. Update the progress file.
   5. Revisit the later tasks with what this one taught (see Replanning).
   6. If `project-map` is there, refresh the map after each merged task.
5. **Report.** See Report.

## Task sessions

Each task runs all of `deliver` in its own top-level session, never an in-process subagent. A subagent could start the checker and crosscheck (Claude Code allows three levels of subagents). But only a top-level session can wait on a PR the normal way, and a separate session keeps each task's context apart from the coordinator's and can be resumed. The coordinator keeps only the progress file and each task's run log, so its context stays small however long the run is.

The contract between the coordinator and a task is the task's `deliver` run log (its `Current step` line) plus the PR state. It is not the session's last message. A session that dies is resumed from its run log by a new session. At most 2 resumes per task. After that, the task is `blocked`.

**How the session starts `deliver`.** The prompt starts with `/deliver <brief>` (`$deliver` in T3). Claude Code expands a user-invoked skill named at the start of a prompt. The docs don't say whether that holds for a skill with `disable-model-invocation`, so the brief also gives the absolute path of the installed `deliver` skill's `SKILL.md`, to read and follow if the skill didn't load. The coordinator finds the path at intake by resolving the `deliver` link in `~/.claude/skills` or `~/.agents/skills`. The target repo doesn't contain it.

**In T3 Code.**
- Start each task with `t3_thread_launch`, as a top-level thread in a new worktree from the latest default branch (`workspaceStrategy: worktree`, `baseRef: origin/<default>`, `startFromOrigin: true`), since earlier tasks have merged. T3 makes new top-level threads only when the user asks, so the checkpoint asks once: "Start one thread per task?"
- The thread runs all of `deliver`, including its own `watch_pull_request`. `deliver` needs no special rule for this.
- The coordinator waits with `t3_thread_wait`. On a timeout with `next`, it ends its turn and is woken when the thread finishes.
- Watchdog: when a task starts, the coordinator sets a one-time `schedule_task` bound to its own thread, at the task's time limit (`deliver`'s 2 hours of watching plus the build time). If it fires and the task hasn't reported, the coordinator reads the run log, marks the task `ready` or `blocked`, and moves on. It removes the schedule when the task ends.
- The coordinator records each task's worktree path. After the task merges, it removes that worktree, and only that one.

**In the Claude Code CLI.**
- Start each task with `claude --bg "/deliver <brief>"` (the prompt is positional; `--bg` can't be combined with `-p`), with a permission mode that lets it run unattended. Without one, the session stops at "Needs input" and waits forever.
- The session runs all of `deliver`, including `pr-wait` under Monitor. A Monitor watch lasts at most 30 minutes, so it restarts.
- The coordinator subscribes with `SendMessage` and `notify_when_idle`. Outside T3, `deliver` doesn't end its turn while it waits on a PR, so idle means the task is done, or it stopped on a question. Then the coordinator reads the run log. `claude agents --json --all` gives the session's state (`working`, `blocked`, `done`, `failed`, `stopped`), and `claude logs <id>` gives its output.
- Background sessions are a research preview in Claude Code.

**In Codex.** `codex exec` runs a task as one long command. It has no notification, so the coordinator waits on the command itself. Untested.

## Task brief

`briefs/<id>.md` in the progress folder. It holds:
- The mode, merge (or `ready` for a task whose check wasn't approved at the checkpoint), and the absolute path of the installed `deliver` skill, as a fallback.
- The task text, out of scope, and the approved success check. The success check is fixed: `deliver` uses it as its intake check and can't weaken it.
- The PRD excerpt for the requirements this task covers, and the ADRs that apply.
- The run-log slug to use, so the coordinator can find the log.
- Explicit permission to start subagents and `delegate_task` children for `deliver`'s checker and crosscheck.
- The unclear-points rule below, and the helpers to use when present.

## Unclear points

Nobody is there to ask after the checkpoint.

- **Easy to undo** (naming, a local structure, an internal default, a UI detail the PRD doesn't fix): decide, and write an ADR with the status `accepted (decided unattended; the owner may reverse it)`. The ADR goes in that task's PR, so it is reviewed and merged with the code. The report lists it.
- **Hard to undo** (data model or migration, a public API or file format, a new paid service or dependency, auth, security, deleting data): park the task. Write the question in `needs-your-call.md` with the options and a recommended one. The tasks that depend on it are parked too. Independent tasks go on.

A task session that finds a hard-to-undo question stops before building and reports it. The coordinator parks the task.

## Task states

`todo`, `running`, `merged`, `ready` (stopped at ready: a production deploy, a same-model review, or a dispute), `draft` (unverified or inconclusive), `blocked`, `parked` (waiting on me).

A task that isn't `merged` holds up every task that depends on it. Independent tasks go on.

## Replanning

After each task, the coordinator may improve the later tasks: correct a brief, split a task that turned out too big, or add a task the work showed was missing.

Only success checks I approved at the checkpoint can lead to an unattended merge. So:
- A split task may merge only if its parts together keep the approved check. Each part gets its share of it, and the last part proves the whole.
- A new task, or any task whose check changed, runs in ready mode (`/deliver ready`), so it never merges unattended. Tasks that depend on it wait. The report lists it, with its check, under Needs your call.

It may not drop a PRD requirement, move one to "out of scope", or weaken an approved success check. Those are lowered bars. They go in `needs-your-call.md` and are never done silently.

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
- `tasks.md`: one row per task with id, title, requirements, dependencies, status, PR link, and the path of its `deliver` run log.
- `coverage.md`: PRD requirement to tasks and status.
- `needs-your-call.md`: open questions, each with options and a recommended one.
- `briefs/<id>.md`: each task's brief.

## Report

- Tasks: status, PR link and merge commit for each.
- Coverage: every PRD requirement with its status. Requirements not done come first.
- Needs your call: parked tasks and their questions, `ready` tasks and why they stopped, and lowered bars the run proposes.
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
- Which permission mode a `claude --bg` task session gets. The docs confirm `--dangerously-skip-permissions` carries over to a `--bg` session, but not whether `--permission-mode` does. Check in the first test.
- Under T3: whether `$deliver` at the start of a `t3_thread_launch` message loads the skill, or the thread falls back to the path. Check in the first test.
- Whether a `claude --bg` session keeps the Agent tool. The docs leave it out of the tools for background *subagents*. A `--bg` session is a main session, so it should keep it. Check in the first test.
- Under T3: that the one-time `schedule_task` watchdog wakes the coordinator, and that `t3_thread_wait` wakes it when a task thread finishes. Check in the first test.

## Credits

Looping an agent over a PRD with a progress file follows Geoffrey Huntley's "Ralph" loop. No text is copied.
