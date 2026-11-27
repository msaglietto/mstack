---
name: verify-<app>
description: Start, check, drive and stop <app>, with a map of its features and entry points. Use when verifying a change to <app>, or when called from verify-changes.
---

<One or two lines: what the app is and what this skill is for. The feature map is in features/index.md.>

App root: <the folders that belong to this app, and the shared packages it uses>

## Start

<Commands from a clean checkout to a running app: install, env, data, start. Ports. Env var names and where their values come from, never the values. Test data and how to reset it. Whether a second copy can run next to the first, and how.>

## Ready check

<One read-only command that says the app is up and usable, including logged in when that is needed.>

## Drive

<The tool to use. Stable handles: routes, test ids, commands. How to log in.>

## Evidence

<What to capture for this app (screenshot, response body, CLI output, a read-only data check) and how.>

## Stop

<Stop only what you started. Reset the data you changed. Keep the evidence.>

## Limits

<What can't be checked locally, and why: a human-only login, a paid service, a production-only system.>
