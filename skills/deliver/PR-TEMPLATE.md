# PR body template

Fill each part with real content. Keep the body short. Write plain, literal English.

For a draft PR that is not verified, put this as the first line:

```
Unverified: <what could not be proven, and why>
```

Then the body:

```
## Problem

<What is wrong or missing today, and who is affected. One short paragraph. Say the problem before the change.>

## Change

<What this PR does about it. A few lines or bullets. Name the main files or behaviours.>

## Verification

- Success check: <claim and where it is checked>
- Type: <adds or fixes behaviour | keeps behaviour>
- Command: <exact command>
- Before: <result on the base>
- After: <result on this branch>
- Verdict: <VERIFIED | NOT VERIFIED | INCONCLUSIVE>
- Checked by: <checker and model, or "same-model subagent">
- Lowered bars: <list, or "none">
- Not verified: <what stayed unproven, or "nothing">
- Screenshots: <PR link or file with the before/after table, or "no UI change">
- Project skill: <verify skills used, comma-separated, or "no project verify skill">

## Crosscheck

- Reviewers: <who ran, with provider and model; the author's model; missing providers, or "none missing"; say "own model only" if so>
- Rounds: <number used of budget>

| Reviewer (provider, model) | Round 1 | Round 2 |
|---|---|---|
| <provider, model> | <VERDICT score, e.g. APPROVE 9, CHANGES 6, or no score> | <same> |

Add one column per round used.

- Open items: <ids with state and one-line reason, or "none">
- Follow-ups: <declined ids with reason, or "none">
```

Rules:
- Copy the `## Verification` block from the `verify-changes` output. That skill is the single source for its format.
- Copy the `## Crosscheck` block from the `crosscheck` output. That skill is the single source for its format.
- If a check is red on the base and you rely on the base-red exception, put one line at the top of the body: `Red on base: <check>, not made worse by this PR`. If CI skipped a job because of it, add `; skipped in CI, checked locally: <job>` to the same line.
- Do not add lines about AI, a model, or "generated with" tools. The Verification and Crosscheck fields name reviewers because they are facts about the checks. Nothing else names a model.
- Declined review items go in the body as follow-ups.
- If the run edited a project verify skill, add one line at the end of `## Change`: `Verify skill: <what changed>`.
- If a crosscheck dispute is open, add a `## Disputed` section with both sides.
