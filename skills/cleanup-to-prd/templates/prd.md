# PRD: {{fill: cleanup name}}

Id: {{fill: 2 to 4 capital letters, unique among the PRDs in docs/prd}}
Status: {{fill: draft | approved YYYY-MM-DD}}
Date: {{fill: YYYY-MM-DD}}
Source: cleanup-to-prd run {{fill: notes slug}}, base commit {{fill: short sha}}

## Summary

{{fill: two or three sentences: what goes away or gets simpler, and why it pays back}}

## Problem

{{fill: what the code does today that costs something: the friction for whoever reads or changes it, how often that area changes, and the bugs or slow changes it has caused, with paths}}

## Success

{{fill: the observable change after it ships: lines, files, dependencies or concepts removed, with numbers, and that behaviour is the same}}

## Evidence

{{fill: one line per command that produced the evidence: the exact command, the tool version, and what it reported at the base commit. Readings without a command: the paths read and what they showed. Each requirement repeats the part it rests on in its Evidence: line.}}

## Requirements

{{fill: one block per requirement, in this form. A task session sees only its own blocks, so each one stands alone. Copy the "Before building:" line word for word into every block:

- **<Id>-R1.** <one change someone can observe, naming exact paths and symbols, written as a claim that can be false>
  Evidence: <the pinned command or the reading that found it, and what it showed at the base commit; with a Needs: line, what it shows once those requirements are in place>
  Before building: once the requirements on the Needs: line are in place, rerun the Evidence command, or redo the reading it names. If the user's answer in this brief rescoped this requirement, compare against that. If the paths and symbols are no longer as described (line numbers may move), build nothing for this task and end with `Result: park <Id>-R<n>: evidence is stale (<what changed>). Options: drop it, or rescope it to <revised claim> with Check: <revised check>. Recommended: <one, and why>.` Never widen scope to make up for it.
  Keep: <what this change must leave alone, with the reason, or "none">
  Needs: <Id>-R<n>, built and merged in an earlier task <leave the line out if there are none>
  Check: <the change happened, with a threshold: everything expected to differ before and after, such as the evidence-tool diff or the mutation comparison>; <behaviour stayed: named command that exercises the touched code, same pass or fail for every remaining test, the removed tests named, where>. For a change the user accepted as a behaviour change: <a test that fails before and passes after>.
  Decided: <the outcome of one settled decision this requirement rests on, including defaults marked "default"; one line per decision; leave it out if there is none>

A requirement that removes, merges or rewrites tests also has:
  Covered by: <for each affected test: the behaviour it covered and the test that still covers it, or "only removed code">
and, unless every affected test is "only removed code", its Check adds the exact mutation command on the modules that remain (mutants matched by file, mutator and original code; each one killed before is killed after; removed sites listed), or the recorded coverage command (no branch or block covered before is uncovered after), and names the tool's output folders as not committed.}}

## Decisions

{{fill: one line per settled decision: the decision, the reason, and "hard to undo" where it is}}

## Defaults taken

{{fill: easy-to-undo points where the recommendation was taken without a view from the user, or "none". Each also sits in a Decided: line under the requirements it shapes.}}

## Must not touch

{{fill: what the cleanup leaves alone: public interfaces kept, files with hidden users found in triage, code an ADR protects, each with the reason. Each requirement repeats what applies to it in its Keep: line.}}

## Out of scope

{{fill: one line per item, with the reason, including candidates in this theme the user did not pick}}

## Later

{{fill: follow-up cleanups this one makes possible, or "none"}}

## Assumptions and risks

{{fill: what we believe but haven't proven (for example, no caller outside this repo), and what could make this fail, or "none"}}

## Open questions

{{fill: easy-to-undo questions only, each with its default, or "none". A hard-to-undo question here keeps the status draft.}}

## Related

{{fill: other PRDs and the order to build them, and the ADRs this touches, or "none"}}
