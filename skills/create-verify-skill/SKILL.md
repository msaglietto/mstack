---
name: create-verify-skill
description: Write or refresh a project's verify-<app> skills, which say how to start, check, drive and stop each app, plus a map of its features and entry points. Run /create-verify-skill [app] in a project repo.
disable-model-invocation: true
argument-hint: "[app]"
---

You write a verify skill for each runnable app in this project, or refresh the ones that exist. A verify skill says how to start, check, drive and stop the app. It also holds a map of the app's features and every way a user reaches them. Later, `verify-changes` uses it to prove a change in the running app.

The user is present. You may ask questions. Use the harness question tool: `AskUserQuestion` in Claude Code, `request_user_input` in Codex.

## Hard rules

- Never change product code. If the app can't start without a code change, report exactly what is missing.
- Never write a secret value. Write the env var name and where the value comes from (`.env.local`, a password manager item, CI secrets).
- Leave every change uncommitted.
- Ask the user to confirm the app list and the 5 most used features.
- Never overwrite an existing path.

## Modes

With `[app]`: if `.agents/skills/verify-<app>` exists, refresh it. Otherwise create it.

Without `[app]`: refresh every verify skill in `.agents/skills/verify-*`. Then list the runnable apps that have none, and ask the user which to create. If there are no verify skills yet, run Create for every app.

## What you write

One skill per runnable app (web, mobile, API, CLI, desktop):

```
.agents/skills/verify-<app>/
  SKILL.md
  features/
    index.md
    <id>.md
  scripts/            optional helpers, executable, each with its usage shown
.claude/skills/verify-<app> -> ../../.agents/skills/verify-<app>
```

`.agents/skills/` is read by Codex and other agents. The symlink lets Claude Code load the same copy. From the repo root, run:

```
mkdir -p .claude/skills
ln -s ../../.agents/skills/verify-<app> .claude/skills/verify-<app>
```

If `.claude/skills/verify-<app>` already exists, skip it and tell the user.

Build the files from the templates in this skill's directory. Copy each one, then fill every placeholder:
- `templates/SKILL.md` for the app skill.
- `templates/index.md` for `features/index.md`.
- `templates/feature.md` for each `features/<id>.md`.

No `<...>` may be left in the output. Check with `grep -rn '<[a-zA-Z][^>]*>' .agents/skills/verify-<app>` and fix every hit that is a placeholder.

The generated `SKILL.md` frontmatter has two keys:
- `name: verify-<app>`
- `description: Start, check, drive and stop <app>, with a map of its features and entry points. Use when verifying a change to <app>, or when called from verify-changes.`

Do not add `disable-model-invocation`. Agents must be able to load it.

### Sections of the app skill

- **App root** (one line above the sections): the folders that belong to this app, and the shared packages it uses. `verify-changes` uses it to tell whether a diff touches this app.
- **Start.** Commands from a clean checkout to a running app: install, env, data, start. Ports. Env var names and where their values come from. Test data and how to reset it. Whether a second copy can run next to the first, and how.
- **Ready check.** One read-only command that says the app is up and usable, including logged in when that is needed.
- **Drive.** The tool (Playwright, curl, the CLI itself, the harness's device tools for mobile). Stable handles: routes, test ids, commands. How to log in.
- **Evidence.** What to capture for this app (screenshot, response body, CLI output, a read-only data check) and how.
- **Stop.** Stop only what you started. Reset the data you changed. Keep the evidence.
- **Limits.** What can't be checked locally, and why: a human-only login (OAuth, 2FA), a paid service, a production-only system.

### Feature map

`features/index.md` lists every feature, one line each: id (kebab-case), one line in user words, **Touches** (coarse code areas, folders or routes), and a status: `driven <date> <commit>` or `not driven yet`. Touches is on the index line so that every feature has one, driven or not. Keep it coarse, so it stays true longer.

Each `features/<id>.md` has:
- **What it is**, in user words.
- **Entry points**: every way a user reaches the feature (menu, deep link, keyboard shortcut, API call, CLI flag).
- **Steps**: one list per entry point. Each step is an action and what you see after it.
- **Proof**: the observable result that shows the feature works. For a change to data, add a second read-only view of the data.
- **Watch out**: things that trip a run (timing, flaky loading, needed data).

Write no function names or file-level detail outside Touches. They go stale fast.

## Create

1. **Check what exists.** Pick the mode for each app (see Modes). Apps that already have a verify skill go to Refresh.
   Done when you know which apps to create and which to refresh.
2. **Read the repo.** Look at package scripts, the Makefile, the README, docker compose, CI workflows (they show how the app is really built and started), and any e2e harness already there. List the runnable apps. Ask the user to confirm the list.
   Done when the user has confirmed the app list.
3. **Make it run.** Start each app from a clean checkout, following only what you will write down. If it doesn't start, fix the steps, or report exactly what is missing.
   Done when each app starts and passes a ready check, or the blocker is written down.
4. **Write the app skill.** Fill `templates/SKILL.md` for each app. Create the symlink.
   Done when each app has a `SKILL.md` with all six sections and a symlink.
5. **Map the features.** Index every feature you find in routes, screens, commands and endpoints, each with its Touches. You can't see usage, so ask the user to confirm the 5 most used. Write full entries for those 5.
   Done when `features/index.md` lists every feature, and the user confirmed the top 5 and each has a full entry.
6. **Drive them.** Drive each full entry for real, through every entry point. Fix the entry until it works, or record the gap under Watch out or Limits. Mark it `driven <date> <commit>`. Leave the rest `not driven yet`.
   Done when each full entry is marked `driven` or has its gap written down.
7. **Hand-off test.** Start a fresh subagent. Give it only the path of the generated skill, nothing else. It must start the app, pass the ready check, drive one feature, and stop the app. If it fails, fix the skill and run the test again.
   Done when a fresh subagent passes all four, or the failure is in the report.
8. **Finish.** Stop every app you started, with the Stop steps you wrote. Leave the changes uncommitted. Write the report (see below).
   Done when nothing you started is still running and the report is written.

## Refresh

Run it on a project that already has verify skills.

- **Start, Ready check, Stop.** Run them. Fix what no longer works.
- **Index.** Compare it with the current routes, screens, commands and endpoints. Check that each Touches line still matches the code. Add new features as `not driven yet`. A feature that seems gone needs a code reference that shows it is gone before you remove it.
- **Driven entries.** Drive each one again. Update its date and commit.
- **Map and app disagree.** If the app no longer does what a Proof line says, report it as a possible bug. Don't edit the map to match.
- **Check the links.** Each `.claude/skills/verify-<app>` symlink exists and points to the right place. Add a missing one. Never replace a path that exists.

Then run the hand-off test (Create step 7). Finish the same way as Create: uncommitted, with a report.
Done when each old entry is checked, changed or reported, and the report is written.

## Secrets and logins

- A secret value never goes into the skill.
- A human-only login (OAuth, 2FA) goes under Limits as a prerequisite. Entries behind it are unreachable. Mark them so, and never call them verified some other way.
- If the project can create a test account with a seed or script, use that and write down how.

## Report

End with:
- Apps: each app and its skill path.
- Features indexed: the number.
- Features driven: the number, and which ones.
- Limits: what can't be checked, and the blockers.
- Hand-off test: passed or failed, and why.
- Possible bugs: map and app disagreements, or "none".
