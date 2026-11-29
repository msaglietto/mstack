# Design: create-verify-skill

Status: built. First real run: a web app (Astro on Cloudflare Workers): 9 features indexed, 5 driven, and the hand-off test passed. Refresh tested on the same app: 5 entries re-driven, the hand-off test needed three rounds. Second project: a CLI (35 features indexed, 5 driven, the hand-off test passed twice). Still to test: one `/deliver` run that uses a verify skill. Where this document and the skill differ, the skill wins.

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
- **Start.** Commands from a clean checkout to a running app: install, env, data, start. Ports. Env var names and where their values come from, never the values. Test data and how to reset it. Whether a second copy can run next to the first, and how. Check first whether the app is already running; if so, use it and never stop it. Note exit codes that are non-zero in normal use.
- **Ready check.** One read-only command that says the app is up and usable, including logged in when that's needed.
- **Drive.** The tool (Playwright, curl, the CLI itself, the harness's device tools for mobile). Stable handles: routes, test ids, commands. How to log in. Commands run from the repo root and work in a new shell; state lives in files in a per-run temp folder, never a secret. A pointer file inside the checkout, in a gitignored folder, holds its path. The run records the id of everything it creates. Used on its own with no change named, it runs a smoke check and reports that it proves the setup works, not any change.
- **Evidence.** What to capture for this app (screenshot, response body, CLI output, a read-only data check) and how. It goes in the caller's evidence folder.
- **Stop.** Stop only what this run started. Delete by the recorded ids, never by a name pattern, and never let an unset or empty variable widen a delete. It works after a partial run. Reset the data you changed. Keep the evidence. Remove the per-run temp folder.
- **Limits.** What can't be checked locally, and why: a human-only login (OAuth, 2FA), a paid service, a production-only system.

### Feature map

`features/index.md` lists every feature found, one line each:
- id (kebab-case)
- one line in user words
- Touches: coarse code areas (real paths: folders or routes, not individual files, no aliases), so a run can tell which features a diff touches and a new file in a folder still matches. A single file is listed only when it sits alone outside any feature folder, such as a root config file or a package manifest. Coarse on purpose, so it stays true longer
- status: `driven <date> <commit>` or `not driven yet`

Each `features/<id>.md` has:
- **What it is**, in user words.
- **Entry points**: every way a user reaches it (menu, deep link, keyboard shortcut, API call, CLI flag).
- **Steps**: for each entry point, the actions and what you see after each. Each step is a command you can run as written.
- **Proof**: the observable result that shows the feature works. For a change to data, also a second read-only view of the data. Each check must be able to fail.
- **Watch out**: things that trip a run (timing, flaky loading, needed data).

Touches is on the index line so every feature has one, driven or not. Shared code (layouts, global styles, shared helpers, middleware, config files, static assets) goes in the Touches of every feature that uses it.

No function names or file-level detail outside Touches. They go stale fast.

## Create

1. **Check what exists.** With an app name: refresh its verify skill if it exists, else create it. Without one: refresh every existing verify skill, then ask which apps without one to create.
2. **Read the repo.** Look at package scripts, Makefile, README, docker compose, CI workflows (they show how the app is really built and started), and any e2e harness already there. List the runnable apps. Ask the user to confirm the list. This skill runs with the user present, so asking is fine.
3. **Make it run.** Start each app from a clean checkout, following only what you will write down. If it doesn't start, fix the steps or report exactly what is missing. Never change product code.
4. **Write SKILL.md** for each app.
5. **Map features.** Index every feature you find in routes, screens, commands and endpoints. Ask the user to confirm the 5 most used, since you can't see usage. Write full entries for those 5.
6. **Drive them.** Drive each full entry for real, through every entry point. Fix the entry until it works, or record the gap under Watch out or Limits. Mark it `driven`.
7. **Hand-off test.** Give a fresh subagent only the generated skill. It must start the app, pass the ready check, drive one feature, and stop the app. If it fails, fix the skill and repeat. A step it had to adapt or guess is a finding. If its findings change Start, the ready check, Drive or Stop, run it again with a new subagent.
8. **Finish.** Leave the changes uncommitted. Report the apps, the features indexed, the features driven, and the limits.

## Refresh

Same skill, run on a project that already has verify skills.

- **Start, Ready check, Stop**: run them. Fix what no longer works.
- **Index**: compare it with the current routes, screens, commands and endpoints. Check that shared code is on every feature that uses it, and that every line lists real paths, as folders and routes rather than single files. Add new features as `not driven yet`. A feature that seems gone needs a code reference before you remove it.
- **Driven entries**: drive each one again.
- **Map and app disagree**: if the app no longer does what a Proof line says, report it as a possible bug. Don't edit the map to match. Any output that differs from an existing map, entry, or older verify skill (also one in another layout) is reported the same way, with the old and new values.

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
1. Run it on two different kinds of project. Done: a web app and a CLI.
2. Then run `/deliver` on one of them, and check that the Verification section cites the feature entry points, and that the checker uses the skill and doesn't write its own probes. Not done yet.

## Decisions

- Upfront, then grows from runs (owner's call).
- Location: `.agents/skills/verify-<app>/` plus a relative `.claude/skills` symlink (owner's call).
- One verify skill per runnable app (owner's call).
- First run: index every feature, write and drive the top 5, and mark the rest `not driven yet` (owner's call).
- Refresh by rerunning the same skill, with no maintain skill (owner's call).
- A run that touches a `not driven yet` feature writes and drives its entry first. Otherwise the feature is not verified (owner's call).
- Removing map entries or weakening proof is a lowered bar. A mismatch between the map and the app is reported as a possible regression, never fixed in the doc (owner's call).
- Every feature carries a coarse Touches part on its index line, so runs can match a diff to any feature, driven or not. A diff that matches no feature is not a pass.

## Learned from first run

- Shared code was listed under one feature only (a layout used by four pages sat under the home page). A change there would look like it touched one feature. Shared code now goes in the Touches of every feature that uses it.
- Agent shells often lose variables between calls. Commands now work in a new shell, with state in files in a per-run temp folder, never a secret.
- Fixed temp paths (`/tmp/<name>`) clash between parallel runs and were never removed. The skill now uses one per-run temp folder, and Stop removes it.
- The hand-off test found weak spots, and the fixes were checked by hand, not by a fresh agent. A rerun is now needed when the fixes change Start, the ready check, Drive or Stop.
- The generated description named only the app id ("web"). It now names the app in words too. Evidence goes in the caller's folder.

## Learned from Refresh run

- Run state sat in a fixed `/tmp/<name>.run`, which clashes between two clones. The pointer file now lives inside the checkout, in a folder confirmed gitignored with `git check-ignore`. Every command runs from the repo root.
- Stop used a name pattern, and an unset variable would have widened it to match everything. It also missed things with no name. The run now records the id of everything it creates, when it creates it. Stop deletes by those ids, checks each value is set, and works after a partial run.
- Start didn't look for a running copy, and one status command exits 1 when nothing runs, which breaks `&&` chains. Start now checks first and never stops what it didn't start. Exit codes are written down. A claim about output is written only after seeing it, because one claim about page format was false.
- Steps pointed to other files in prose, and a lookup was left unwritten. A text search for a bare class name also matched inline CSS, so the check could not fail. Each step is now a command you can run, each Proof must be able to fail, and a step the hand-off agent had to adapt or guess is a finding.
- Touches missed config files and static assets, and some lines used aliases such as "same as above". Those are now listed, every line lists real paths, and Refresh checks both.
- Used alone with no change named, the skill had no defined job. It now runs a smoke check (start, ready check, each driven Proof, stop), saves evidence outside the repo, and reports that it proves the setup works, not any change.

## Learned from CLI run

- The run listed about 30 single files per feature, so a new file in one of those folders matched nothing. Touches now lists folders and routes, not files. A single file is listed only when it sits alone outside any feature folder (a root config file, a package manifest). Over-matching is safe; missing a feature is not. Refresh checks this.
- The run found outputs that differed from the old map or an older verify skill (a changed number, a new line in an output file, extra keys in JSON), and reported "Possible bugs: none" while listing them elsewhere. Every such difference now goes under Possible bugs with the old and new values, also when the older skill is in another layout. The user decides whether it matters.
- The leftover-placeholder check matched `<brief.md>` in real CLI usage text. Template slots are now written `{{fill: ...}}`, and the check is `grep -rn '{{fill:' .agents/skills/verify-*`. No hit may remain.

## Open questions

None right now.

## Credits

The idea of a generated per-project verification skill with a feature map comes from pstack's create-verification-skill and maintain-verification-skill (Lauren Tan). Using one skill for both setup and refresh follows Matt Pocock's note on why he kept a separate verify mode out of his skills. No text is copied.
