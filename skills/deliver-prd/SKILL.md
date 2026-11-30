---
name: deliver-prd
description: Plan one or more PRDs into tasks with the user once, then run each task through deliver unattended, and report what merged and what waits on the user.
disable-model-invocation: true
argument-hint: "<prd files...> | resume [run]"
---

You turn PRDs into merged PRs. First you plan the tasks with the user, once. Then the user leaves, and you run each task through `deliver`, one at a time. At the end you write one report.

The user is present for intake, plan and checkpoint. You may ask questions there. Use the harness question tool: `AskUserQuestion` in Claude Code, `request_user_input` in Codex. After the checkpoint nobody answers. Follow Unclear points.

## Authority

Same as `deliver`, for each task. Also:

- Never merge yourself. Only `deliver`'s merge gate merges.
- Never edit the PRDs.
- Never push to the default branch.
- Never weaken an approved success check, drop a PRD requirement, or move one to "out of scope" without the user (see Replanning).

## Modes

- `/deliver-prd <prd files...>`: intake and planning with the user, then the unattended run.
- `/deliver-prd resume [<run>]`: continue a stopped run from its progress file. Without `<run>`, list the runs for this repo under `~/.local/state/mstack/runs/<repo>/prd-*/` and ask which one. Read `log.md`, `tasks.md` and `needs-your-call.md`. Reset any `running` task to the state its run log and PR show. Then go on at Flow step 4. Items the user answered in `needs-your-call.md` unpark their tasks.

## Progress folder

`~/.local/state/mstack/runs/<repo>/prd-<slug>/`, outside the repo. Make `<slug>` a short name in lowercase with dashes. Build the files from the templates in this skill's directory. Copy each one, then fill every placeholder. Every slot is written `{{fill: ...}}`. No `{{fill:` may be left in a written file. Check with `grep -rn '{{fill:' <progress folder>` and fix every hit.

- `log.md`: one `Current step:` line near the top, updated in place, then decisions and events, appended. Never add a second `Current step` line.
- `tasks.md`: one row per task (`templates/tasks.md`).
- `coverage.md`: each PRD requirement, its tasks and its status (`templates/coverage.md`).
- `needs-your-call.md`: open questions, each with options and a recommended one (`templates/needs-your-call.md`).
- `briefs/<id>.md`: each task's brief (`templates/brief.md`).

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
3. **Checkpoint** (the user is here). Show the task list, each success check, the dependencies, the coverage table, the three intake results, and the open questions, each with a default. Ask for approval of the plan with the question tool. In T3 Code, ask in the same call: "Start one thread per task?" Also ask for an optional task limit or time limit for the run. Put the changes the user asks for into the files before the run starts. After this, nobody is there to ask.
   Done when the user approved the plan, the files match it, and (in T3 Code) the user said yes to one thread per task. If the user said no in T3 Code, stop and say that the run cannot go on.
4. **Run.** Repeat until a stop condition (see Stopping):
   1. Pick the first task that is `todo` and whose dependencies are all `merged`.
   2. Write its brief (see Task brief) and start its session (see Task sessions). Set the task to `running`.
   3. Wait until the task ends: its `deliver` run log says `Current step: reported`. If its session dies first, resume it (see Task sessions).
   4. Read the run log and the PR state. Set the task's status (see Task states). Update `tasks.md`, `coverage.md` and `log.md`.
   5. Revisit the later tasks with what this one taught (see Replanning).
   6. If `project-map` is present, refresh the map after each merged task.

   Done when a stop condition holds.
5. **Report.** Write the report (see Report) and put it in `log.md`. Set the log's current step to `reported`.
   Done when the report is shown and `Current step: reported`.

## Task sessions

Each task runs all of `deliver` in its own top-level session. Never use an in-process subagent for it. The coordinator (you) keeps only the progress folder and each task's run log.

The contract between you and a task is its `deliver` run log (the `Current step` line) plus the PR state. It is not the session's last message.

A session that dies is resumed by a new session, which reads the run log (see `deliver`, Run log). Resume at most 2 times per task. After that the task is `blocked`.

**How a session starts `deliver`.** The prompt starts with `/deliver <brief>` (`$deliver` in T3 Code). For a task in ready mode: `/deliver ready <brief>`. The brief also gives the absolute path of the installed `deliver` skill's `SKILL.md`, to read and follow if the skill did not load.

### In T3 Code

- Start each task with `t3_thread_launch`, as a top-level thread in a new worktree from the latest default branch: `workspaceStrategy: worktree`, `baseRef: origin/<default>`, `startFromOrigin: true`. Earlier tasks have merged, so the base is current.
- The thread runs all of `deliver`, including its own `watch_pull_request`.
- Wait with `t3_thread_wait`. On a timeout with `next`, end your turn. T3 wakes you when the thread finishes.
- Watchdog: when a task starts, set a one-time `schedule_task` bound to your own thread, at the task's time limit (`deliver`'s 2 hours of watching plus the build time). If it fires and the task has not reported, first stop the thread with `t3_thread_interrupt`. Then read the run log, mark the task `ready` or `blocked`, and move on. Without the stop, two tasks could run at once and the old one could still merge. Remove the schedule when the task ends.
- Record each task's worktree path in `tasks.md`. After the task merges, remove that worktree, and only that one.

### In the Claude Code CLI

- Start each task with `claude --bg "/deliver <brief>"`. The prompt is positional. `--bg` cannot be combined with `-p`. Use a permission mode that lets it run unattended. Without one, the session stops at "Needs input" and waits forever.
- The session runs all of `deliver`, including `pr-wait` under Monitor. A Monitor watch lasts at most 30 minutes, so it restarts.
- Subscribe with `SendMessage` and `notify_when_idle`. Outside T3 Code, `deliver` does not end its turn while it waits on a PR. So idle means the task is done, or it stopped on a question. Then read the run log.
- Use the same per-task time limit as in T3 Code. If a task goes past it, run `claude stop <id>`, then read the run log, mark the task `ready` or `blocked`, and move on. It is not known whether a limit wakes you here. So check `claude agents --json --all` whenever your idle subscription expires and on each wake.
- `claude agents --json --all` gives the session's state (`working`, `blocked`, `done`, `failed`, `stopped`). `claude logs <id>` gives its output.
- Background sessions are a research preview.

### In Codex

Run each task with `codex exec`, as one long command. There is no notification, so wait on the command itself. This path is untested.

## Task brief

Write `briefs/<id>.md` from `templates/brief.md`. It holds:

- the mode (merge, or `ready` for a task whose check the user did not approve at the checkpoint), and the absolute path of the installed `deliver` skill
- the task text, out of scope, and the approved success check. The success check is fixed: `deliver` uses it as its intake check and cannot weaken it.
- the PRD excerpt for the requirements the task covers, and the ADRs that apply
- the run-log slug to use, so you can find the log. Record the log's path in `tasks.md`.
- explicit permission to start subagents and `delegate_task` children for `deliver`'s checker and crosscheck
- the no-questions rule: nobody answers questions, so the session never uses the question tool. Where `deliver` says to ask, it takes `deliver`'s safe path and puts the question at the top of its report.
- the Unclear points rule, and the helpers to use when present
- for a resumed session: the line "Resume the run at this slug. Read its log first."

Done when the file has no `{{fill:` left.

## Unclear points

Nobody is there to ask after the checkpoint.

- **Easy to undo** (naming, a local structure, an internal default, a UI detail the PRD does not fix): decide, and write an ADR with the status `accepted (decided unattended; the owner may reverse it)`. The ADR goes in that task's PR, so it is reviewed and merged with the code. The report lists it.
- **Hard to undo** (data model or migration, a public API or file format, a new paid service or dependency, auth, security, deleting data): park the task. Write the question in `needs-your-call.md` with the options and a recommended one. Park the tasks that depend on it too. Independent tasks go on.

A task session that finds a hard-to-undo question stops before building. It writes the report with the question at the top and sets `Current step: reported`. You see the question in the report and park the task.

## Task states

- `todo`
- `running`
- `merged`
- `ready`: stopped at ready, because of a production deploy, a same-model review, or a dispute
- `draft`: unverified or inconclusive
- `blocked`
- `parked`: waiting on the user

A task that is not `merged` holds up every task that depends on it. Independent tasks go on.

## Replanning

After each task you may improve the later tasks: correct a brief, split a task that turned out too big, or add a task the work showed was missing.

Only success checks the user approved at the checkpoint can lead to an unattended merge. So:

- A split task may merge only if its parts together keep the approved check. Each part gets its share of the check, and the last part proves the whole.
- A new task, or any task whose check changed, runs in ready mode (`/deliver ready`), so it never merges unattended. Tasks that depend on it wait. The report lists it, with its check, under Needs your call.

You may not drop a PRD requirement, move one to "out of scope", or weaken an approved success check. Those are lowered bars. Write each in `needs-your-call.md`. Never do one silently.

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
