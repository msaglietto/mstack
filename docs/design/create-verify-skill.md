# Design: create-verify-skill

Status: built, untested. It has not run on a real project yet (see Testing). Where this document and the skill differ, the skill wins.

## Goal

Give each project a written, tested way to start its app, drive it, and see the result, plus a map of its features and every way a user reaches them. Then `verify-changes` proves a change in the running app, through every entry point of the touched features, without working out the setup again on each run.

It works on any project. mstack only holds skills that apply across projects.

## Why

In a project with no verify skill, `verify-changes` falls back to generic steps. In real runs that showed three problems:

- Each run works out again how to start, log in to and drive the app. Each run can do it differently, so results don't compare across runs.
- "Behaviour unchanged" has no list behind it. The agent checks what it thinks of. Two real regressions passed the author's proof, with tests green, because nobody drove the running app.
- The cheap tools win: tests, jsdom and mocks stand in for the running app.

## Pieces

| Piece | What it does |
|---|---|
| `skills/create-verify-skill/SKILL.md` | User-invoked: `/create-verify-skill [app]`. Creates a project's verify skills, or refreshes them if they exist. |
| `verify-changes` (changed) | Finds and uses the project's verify skills, and adds what each run learns. |
| `deliver` (changed) | Never creates a verify skill during a run. It suggests one in the report. |
| `PR-TEMPLATE.md` (changed) | The `Project skill:` line can name several skills. |

There is no separate maintain skill. Rerunning `/create-verify-skill` refreshes. One skill means nothing drifts apart.

## What it writes

One verify skill per runnable app (web, mobile, API, CLI, desktop). It is committed to the project's repo.

```
.agents/skills/verify-<app>/
  SKILL.md
  features/
    index.md
    <feature>.md
  scripts/            # optional helpers, executable, each with its usage shown
.claude/skills/verify-<app> -> ../../.agents/skills/verify-<app>   # relative symlink
```

`.agents/skills/` is read by Codex and other agents. The symlink lets Claude Code load the same copy.

### SKILL.md sections

- **App root** (one line above the sections): the app's folders and the shared packages it uses, so a run can tell which apps a diff touches.
- **Start.** Commands from a clean checkout to a running app: install, env, data, start. Ports. Env var names and where their values come from, never the values. Test data and how to reset it. Whether a second copy can run next to the first, and how.
- **Ready check.** One read-only command that says the app is up and usable, including logged in when that's needed.
- **Drive.** The tool (Playwright, curl, the CLI itself, the harness's device tools for mobile). Stable handles: routes, test ids, commands. How to log in.
- **Evidence.** What to capture for this app (screenshot, response body, CLI output, a read-only data check) and how.
- **Stop.** Stop only what you started. Reset the data you changed. Keep the evidence.
- **Limits.** What can't be checked locally, and why: a human-only login (OAuth, 2FA), a paid service, a production-only system.

### Feature map

`features/index.md` lists every feature found, one line each:
- id (kebab-case)
- one line in user words
- Touches: coarse code areas (folders or routes), so a run can tell which features a diff touches. Coarse on purpose, so it stays true longer
- status: `driven <date> <commit>` or `not driven yet`

Each `features/<id>.md` has:
- **What it is**, in user words.
- **Entry points**: every way a user reaches it (menu, deep link, keyboard shortcut, API call, CLI flag).
- **Steps**: for each entry point, the actions and what you see after each.
- **Proof**: the observable result that shows the feature works. For a change to data, also a second read-only view of the data.
- **Watch out**: things that trip a run (timing, flaky loading, needed data).

Touches is on the index line so every feature has one, driven or not.

No function names or file-level detail outside Touches. They go stale fast.

## Create

1. **Check what exists.** With an app name: refresh its verify skill if it exists, else create it. Without one: refresh every existing verify skill, then ask which apps without one to create.
2. **Read the repo.** Look at package scripts, Makefile, README, docker compose, CI workflows (they show how the app is really built and started), and any e2e harness already there. List the runnable apps. Ask the user to confirm the list. This skill runs with the user present, so asking is fine.
3. **Make it run.** Start each app from a clean checkout, following only what you will write down. If it doesn't start, fix the steps or report exactly what is missing. Never change product code.
4. **Write SKILL.md** for each app.
5. **Map features.** Index every feature you find in routes, screens, commands and endpoints. Ask the user to confirm the 5 most used, since you can't see usage. Write full entries for those 5.
6. **Drive them.** Drive each full entry for real, through every entry point. Fix the entry until it works, or record the gap under Watch out or Limits. Mark it `driven`.
7. **Hand-off test.** Give a fresh subagent only the generated skill. It must start the app, pass the ready check, drive one feature, and stop the app. If it fails, fix the skill and repeat.
8. **Finish.** Leave the changes uncommitted. Report the apps, the features indexed, the features driven, and the limits.

## Refresh

Same skill, run on a project that already has verify skills.

- **Start, Ready check, Stop**: run them. Fix what no longer works.
- **Index**: compare it with the current routes, screens, commands and endpoints. Add new features as `not driven yet`. A feature that seems gone needs a code reference before you remove it.
- **Driven entries**: drive each one again.
- **Map and app disagree**: if the app no longer does what a Proof line says, report it as a possible bug. Don't edit the map to match.

Finish the same way as Create: uncommitted, with a report.

## Growth from runs (in verify-changes)

- **Pick the skills.** Use each verify skill whose App root (or a shared package it uses) the diff touches. Use the Touches parts of the index to find the touched features.
- **Features not driven yet.** If a touched feature is `not driven yet`, write its full entry and drive it before the before and after runs. If you can't, list it under `Not verified`. Then the verdict can be `VERIFIED` only if the success check was proven another way, in the right place.
- **No match.** A part of the diff inside an app that matches no Touches line (shared code, global styles, a repo-wide sweep) is not a pass. The run names the affected features itself, or lists the gap under `Not verified`.
- **Allowed edits.** Add features and entry points. Fix Start or Drive steps that were wrong. Add Watch-out notes. Mark entries `driven`.
- **Lowered bars.** Removing a feature or an entry point, or weakening a Proof line, is a lowered bar. It needs a written reason, and the lowered-bar scan reports it.
- **Map and app disagree.** Report it as a possible regression. Don't edit the map to match, unless the task is to change that behaviour. Then the map edit is part of the change, and the success check covers it.
- **Commits.** Map edits go in their own commit and are listed in the PR.
- **The independent checker** gets the paths of the verify skills in use, so it doesn't write its own probes.

## deliver

- With no project verify skill, deliver does not create one during a run. That would be a big change outside the task. The report suggests `/create-verify-skill`.
- The PR's `Project skill:` line names every verify skill used, or says "no project verify skill".

## Secrets and logins

- Never write a secret value into the skill. Write the env var name and where the value comes from (`.env.local`, a password manager item, CI secrets).
- A human-only login goes under Limits as a prerequisite. Entries behind it are reported as unreachable, never as verified some other way.
- Test accounts: if the project can create one with a seed or script, use that, and write it down.

## Testing

The frontmatter check doesn't exercise this skill. The real test:
1. Run it on two different kinds of project, such as a web app and an API or CLI.
2. Then run `/deliver` on one of them, and check that the Verification section cites the feature entry points, and that the checker uses the skill and doesn't write its own probes.

Until then, the status stays "built, untested".

## Decisions

- Upfront, then grows from runs (owner's call).
- Location: `.agents/skills/verify-<app>/` plus a relative `.claude/skills` symlink (owner's call).
- One verify skill per runnable app (owner's call).
- First run: index every feature, write and drive the top 5, and mark the rest `not driven yet` (owner's call).
- Refresh by rerunning the same skill, with no maintain skill (owner's call).
- A run that touches a `not driven yet` feature writes and drives its entry first. Otherwise the feature is not verified (owner's call).
- Removing map entries or weakening proof is a lowered bar. A mismatch between the map and the app is reported as a possible regression, never fixed in the doc (owner's call).
- Every feature carries a coarse Touches part on its index line, so runs can match a diff to any feature, driven or not. A diff that matches no feature is not a pass.

## Open questions

None right now.

## Credits

The idea of a generated per-project verification skill with a feature map comes from pstack's create-verification-skill and maintain-verification-skill (Lauren Tan). Using one skill for both setup and refresh follows Matt Pocock's note on why he kept a separate verify mode out of his skills. No text is copied.
