---
name: verify-{{fill: app}}
description: Start, check, drive and stop {{fill: app name in words}} ({{fill: app}}), with a map of its features and entry points. Use when verifying a change to {{fill: app name in words}}, or when called from verify-changes.
---

{{fill: One or two lines: what the app is and what this skill is for. The feature map is in features/index.md.}}

Used on its own with no change named, run a smoke check: Start, ready check, each driven feature's Proof, then Stop. Save evidence in a scratch folder outside the repo. Report that it proves the setup works, not any change.

App root: {{fill: the folders that belong to this app, and the shared packages it uses}}

## Start

{{fill: Commands from a clean checkout to a running app: install, env, data, start. Ports. Env var names and where their values come from, never the values. Test data and how to reset it. Whether a second copy can run next to the first, and how. First check whether the app is already running. If it is, use it and never stop it. Note the exit code of any command that exits non-zero in normal use. Write output claims only after seeing them.}}

## Ready check

{{fill: One read-only command that says the app is up and usable, including logged in when that is needed.}}

## Drive

{{fill: The tool to use. Stable handles: routes, test ids, commands. How to log in. Run every command from the repo root. Every command works in a new shell: state goes in files in the per-run temp folder, never a secret. Its path goes in a pointer file inside the checkout, in a folder confirmed gitignored with `git check-ignore`. Record the id of everything the run creates, when it is created.}}

## Evidence

{{fill: What to capture for this app (screenshot, response body, CLI output, a read-only data check) and how. Save it in the caller's evidence folder.}}

## Stop

{{fill: Stop only what this run started. Delete by the recorded ids, never by a name pattern. Never let an unset or empty variable widen a delete: check it first. Work when the run stopped partway. Reset the data you changed. Remove the per-run temp folder and the pointer file. Keep the evidence.}}

## Limits

{{fill: What can't be checked locally, and why: a human-only login, a paid service, a production-only system.}}
