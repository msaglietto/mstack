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

Every slot in a template is written `{{fill: ...}}`. No `{{fill:` may be left in the output. Check with `grep -rn '{{fill:' .agents/skills/verify-*` and fix every hit. No hit may remain.

The generated `SKILL.md` frontmatter has two keys:
- `name: verify-{{fill: app}}`
- `description: Start, check, drive and stop {{fill: app name in words}} ({{fill: app}}), with a map of its features and entry points. Use when verifying a change to {{fill: app name in words}}, or when called from verify-changes.`

Do not add `disable-model-invocation`. Agents must be able to load it.

### Sections of the app skill

- **Direct use** (one line near the top): when the skill is used on its own with no change named, run a smoke check. Start, ready check, each driven feature's Proof, then Stop. Save evidence in a scratch folder outside the repo. The report says it proves the setup works, not any change.
- **App root** (one line above the sections): the folders that belong to this app, and the shared packages it uses. `verify-changes` uses it to tell whether a diff touches this app.
- **Start.** Commands from a clean checkout to a running app: install, env, data, start. Ports. Env var names and where their values come from. Test data and how to reset it. Whether a second copy can run next to the first, and how. First check whether the app is already running. If it is, use it and never stop it: this run didn't start it. Where a command exits non-zero in normal use (a status command that exits 1 when nothing runs), write down that exit code, so `&&` chains and `set -e` don't break. Write a claim about a command's output only after you have seen it.
- **Ready check.** One read-only command that says the app is up and usable, including logged in when that is needed.
- **Drive.** The tool (Playwright, curl, the CLI itself, the harness's device tools for mobile). Stable handles: routes, test ids, commands. How to log in. Write every command so it works when each call starts a new shell: agent shells often lose variables between calls. Run every command from the repo root. Keep state (ids, cookies, tokens) in files inside one per-run temp folder (for example `T=$(mktemp -d)`). Write its path to a pointer file inside the checkout, in a folder confirmed gitignored with `git check-ignore`, so each checkout has its own. A fixed path outside the checkout clashes between two clones. Never put a secret value in those files. Read secrets from their source each time. Record the id of everything the run creates (rows, records, files, accounts) in the run state at the moment it is created.
- **Evidence.** What to capture for this app (screenshot, response body, CLI output, a read-only data check) and how. Save it in the evidence folder the caller gives (`verify-changes` passes one). Without a caller, use a scratch folder outside the repo.
- **Stop.** Stop only what this run started. Delete what the run created by the ids recorded in the run state, never by a name pattern: a pattern misses things that have no name. An unset or empty variable must never widen a delete or cleanup (`LIKE '$N%'` with `N` unset becomes `LIKE '%'`): check each value is set and non-empty first, and skip the step if not. Stop must work when the run stopped partway and some values were never set. Reset the data you changed. Remove the per-run temp folder and the pointer file. Keep the evidence.
- **Limits.** What can't be checked locally, and why: a human-only login (OAuth, 2FA), a paid service, a production-only system.

### Feature map

`features/index.md` lists every feature, one line each: id (kebab-case), one line in user words, **Touches** (coarse code areas, folders or routes), and a status: `driven <date> <commit>` or `not driven yet`. Touches is on the index line so that every feature has one, driven or not. Keep it coarse, so it stays true longer.

Shared code goes in the Touches of every feature that uses it: layouts, global styles, shared helpers, middleware, config files (build, deploy and runtime config, the package manifest) and static assets. Check this with a search for who imports or uses it. If a shared area is used by nearly every feature, write it in each one anyway. A run must see every feature it can break.

Every index line lists real paths. No aliases, "same as above" or "see the note": a run matches a diff against each line on its own.

Touches lists folders (and routes), not individual files, so a new file in a folder still matches. List a single file only when it sits alone outside any feature folder, such as a root config file or a package manifest. Over-matching is safe; missing a feature is not.

Each `features/<id>.md` has:
- **What it is**, in user words.
- **Entry points**: every way a user reaches the feature (menu, deep link, keyboard shortcut, API call, CLI flag).
- **Steps**: one list per entry point. Each step is an action and what you see after it. Each step is a command you can run as written. Don't point to another file in prose ("see the login feature") without giving the command or a script. Don't leave a lookup unwritten ("save the ids" with no command that gets them).
- **Proof**: the observable result that shows the feature works. For a change to data, add a second read-only view of the data. Each check must be able to fail: try it where it should fail, or on the case before the change, and make sure it matches only the thing it proves. A text search for a bare class name also matches inline CSS, so search for the attribute instead.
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
6. **Drive them.** Drive each full entry for real, through every entry point. Fix the entry until it works, or record the gap under Watch out or Limits. Try each Proof where it should fail, to see that it can. Mark it `driven <date> <commit>`. Leave the rest `not driven yet`.
   Done when each full entry is marked `driven` or has its gap written down.
7. **Hand-off test.** Start a fresh subagent. Give it only the path of the generated skill, nothing else. It must start the app, pass the ready check, drive one feature, and stop the app. If it fails, or its findings make you change Start, the ready check, Drive or Stop, fix the skill and run the test again with a new fresh subagent. A step the subagent had to adapt or guess is a finding: fix the step. Small fixes to one feature's steps don't need a rerun; drive them yourself.
   Done when a fresh subagent passes all four, or the failure is in the report.
8. **Finish.** Stop every app you started, with the Stop steps you wrote. Leave the changes uncommitted. Write the report (see below).
   Done when nothing you started is still running and the report is written.

## Refresh

Run it on a project that already has verify skills.

- **Start, Ready check, Stop.** Run them. Fix what no longer works.
- **Index.** Compare it with the current routes, screens, commands and endpoints. Check that each Touches line still matches the code. Check that shared code (including config files and static assets) is listed on every feature that uses it, and that every line lists real paths, with no aliases or "same as above". Check that Touches lists folders and routes, not long lists of single files: replace such lists with their folders. Add new features as `not driven yet`. A feature that seems gone needs a code reference that shows it is gone before you remove it.
- **Driven entries.** Drive each one again. Update its date and commit.
- **Map and app disagree.** If the app no longer does what a Proof line says, report it as a possible bug. Don't edit the map to match. The same goes for any output that differs from what an existing map, entry, or older verify skill says (a number, a new line in an output file, extra keys in JSON). An older verify skill may sit in another layout. Report each one under Possible bugs with the old and new values. The user decides whether it matters, not you.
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
- Possible bugs: map and app disagreements, and every output that differs from an existing map, entry, or older verify skill (including one in another layout), each with the old and new values, or "none". Don't list them elsewhere instead.
