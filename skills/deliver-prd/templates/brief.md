# Task {{fill: id}}: {{fill: title}}

Mode: {{fill: merge | ready}}
Deliver skill, if `deliver` did not load, read and follow: {{fill: absolute path of the installed deliver SKILL.md}}
Run-log slug: {{fill: slug, lowercase with dashes}}
Resume: {{fill: "no", or "Resume the run at this slug. Read its log first."}}

## Task

{{fill: task text}}

## Out of scope

{{fill: what this task must not do}}

## Success check (approved, fixed)

{{fill: the approved success check: condition, how it is checked, threshold, where}}

Use it as your intake success check, as written. Do not weaken it.

## PRD excerpt

{{fill: the PRD text for the requirements this task covers, with requirement ids}}

## ADRs that apply

{{fill: paths of the ADRs, or "none"}}

## Permissions

You may start subagents and `delegate_task` children for the checker and for crosscheck.

## Unclear points

Nobody answers questions. Never use the question tool. Where `deliver` says to ask, take its safe path and put the question at the top of your report.
- Easy to undo (naming, a local structure, an internal default, a UI detail the PRD does not fix): decide. Write an ADR with the status `accepted (decided unattended; the owner may reverse it)` and put it in this task's PR.
- Hard to undo (data model or migration, a public API or file format, a new paid service or dependency, auth, security, deleting data): stop before building. Write the report with the question at the top, with the options and a recommended one, and set `Current step: reported`.

## Helpers

{{fill: the helpers present in this environment, from: tdd (use it for the build step), domain-modeling (ADR format and location), or "none"}}
