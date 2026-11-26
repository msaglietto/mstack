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

- Success check: <the claim, and where it is checked>
- Command: <the exact command or steps>
- Before: <result on the base>
- After: <result on this branch>
- Verdict: <VERIFIED | NOT VERIFIED | INCONCLUSIVE>
- Checked by: <who ran the independent check, and on which model>
- Not verified: <what stayed unproven, or "nothing">
- Project skill: <the verify-<app> skill used, or "no project verify skill">

## Crosscheck

- Reviewers: <who ran, with provider or model>
- Rounds: <number>
- Verdict per round: <reviewer: APPROVE or CHANGES, per round>
- Open items: <ledger ids still open or follow-up, or "none">
```

Rules:
- Do not add lines about AI, a model, or "generated with" tools. The Verification and Crosscheck fields name reviewers because they are facts about the checks. Nothing else names a model.
- Declined review items go in the body as follow-ups.
- If a crosscheck dispute is open, add a `## Disputed` section with both sides.
