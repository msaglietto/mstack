---
name: crosscheck
description: Have reviewers on other models check a diff, in a limited number of rounds, and track every finding. Use when the user asks to crosscheck a diff or for a cross-model review, or when called from the `deliver` skill.
---

You get reviewers on other models to read a diff. You check each finding against the code, fix what is real, and keep a ledger.

## Reviewers

Use what is available, in this order:
1. T3 `delegate_task`, sent to other providers.
2. The user's `delegate-*` CLIs: the `delegate-grok`, `delegate-opencode`, and `delegate-jcode` skills.
3. A fresh subagent on the same model.

Aim for 2 or 3 reviewers from different providers. Record who actually ran.

If only the same model is available, say so in the output. The `deliver` skill will not merge on a same-model review.

## Reviewer brief

Fill in every field. Send it to each reviewer.

```
You are a read-only reviewer.

Repo: <absolute path>
Base SHA: <sha>
Read the change with exactly: git diff <base>
Intent: <what the change should do>
Out of scope: <what the change should not do>
Success check: <the claim the change must meet>
Check results: <commands run and their results>

You may read files and run read-only commands, such as tests.
You must not edit files, commit, push, comment on the PR, or start subagents.

Reply in this format:
VERDICT: APPROVE or VERDICT: CHANGES
Then one entry per finding:
- severity: blocker | should | nit
- where: file:line
- evidence: a command or test that shows the bug, or a trace (file:line, input, wrong output)
- fix: one short line
```

## Severity

- `blocker`: the intended case is wrong.
- `should`: a real bug that users will hit, within the intent.
- `nit`: everything else. Another code path, a rare case, or a small cost is a nit, whatever label the reviewer gave.

**Evidence rule:** a `blocker` or `should` needs proof: a command or test that shows the bug, or an exact trace through the code. Without proof, treat it as a nit.

## Ledger

Give each finding a stable id: `C1`, `C2`, and so on. Merge duplicates from different reviewers into one id.

States:
- `open`
- `fixed`
- `declined`, with a reason
- `follow-up`

Keep the ledger in the run log when called from `deliver`.

## Rounds

One full review pass by all reviewers is one round.

- **Budget:** 3 rounds. Use 5 when the change touches security, auth, data loss, or concurrency.
- **Early stop:** stop when a round returns only nits.
- **Check as results arrive:** compare each finding with the code as soon as it comes in. Do not wait for the slowest reviewer.
- **Do not edit files** while a reviewer is still reading the same checkout.
- Before the next round, send the new diff with the ledger so reviewers do not repeat old items.

## Scope

If review made the diff bigger, cut first. Delete or narrow code before you add a helper, a lock, or a cache. Do not agree just to end the loop. Declined items become follow-ups in the PR.

## Disputes

If you and a reviewer disagree on a finding, each side may reply twice. Then stop. Record both sides in the ledger. The finding stays `open`, and `deliver` will not merge.

## Output

Done when every finding has a state. Write this section:

```
## Crosscheck

- Reviewers: <who ran, with provider or model; say "same-model only" if so>
- Rounds: <number used of budget>
- Verdict per round: <reviewer: APPROVE or CHANGES, for each round>
- Open items: <ids with state and one-line reason, or "none">
- Follow-ups: <declined ids with reason, or "none">
```
