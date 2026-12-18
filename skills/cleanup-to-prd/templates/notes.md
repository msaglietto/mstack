# Cleanup: {{fill: slug}}

Current step: {{fill: 1 intake | 2 evidence | 3 triage | 4 pick | 5 decide | 6 write | 7 approve | 8 hand off | done}}
Repo: {{fill: absolute path of the repo}}
Base commit: {{fill: full sha of origin/<default> at intake}}
Started: {{fill: YYYY-MM-DD}}

## Scope

{{fill: the area scanned and why: named by the user, or the hot spots with their churn times size numbers}}

## Repo facts

{{fill: languages, test runner, build command, CI checks, entry points, ADRs and glossary terms that matter, project verify skills and the paths they count as UI, the scratch clone path and the setup done in it, the tools folder and what is installed there (versions), the coverage command and its per-file branches when it is the fallback, and per test candidate the exact mutation command that ran, its score and how long it took, or why it failed}}

## Tools run

{{fill: one line per tool: exact command, version, result summary, or "missing" or "failed: reason"}}

## Candidates

{{fill: one block per candidate: id (C1, C2...), name, category, paths and lines, signal, evidence and its source, why the code exists (Chesterton's fence), hidden users checked, deletion test result, cascade (what becomes unused after it), proposed fix, rating, size, hard-to-undo and changes-behaviour flags, theme}}

## Dropped in triage

{{fill: one line per dropped candidate with the reason, or "none"}}

## Picks

{{fill: the candidate ids the user picked, the ones rejected for good with the reason, and the ones left for later}}

## Decisions

{{fill: one line per decision: hard or easy to undo, the answer, the reason, "default taken" when the user had no view}}

## PRDs

{{fill: one line per PRD in build order: path and id (written before the file is created), the candidates it holds, its status, and "handed off <date>" once it was in a /deliver-prd command, or "none yet"}}
