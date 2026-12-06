# PRD: {{fill: feature name}}

Id: {{fill: 2 to 4 capital letters, unique among the PRDs in docs/prd}}
Status: {{fill: draft | approved YYYY-MM-DD}}
Date: {{fill: YYYY-MM-DD}}

## Summary

{{fill: two or three sentences: what it is, who it is for, why now}}

## Problem

{{fill: who has the problem, what they do today, and what hurts about it}}

## Success

{{fill: how we will know it worked after it ships: a measure and a threshold, or the observable change}}

## Requirements

{{fill: one block per requirement, in this form:

- **<PRD id>-R1.** <one behaviour someone can observe, written as a claim that can be false>
  Check: <what is checked, how, the threshold that counts as a pass, and where>
  Decided: <the outcome of one settled decision this requirement rests on, easy or hard to undo; one line per decision; leave it out if there is none>
}}

## Decisions

{{fill: one line per settled decision: the decision, the reason, and "hard to undo" where it is}}

## Defaults taken

{{fill: easy-to-undo points where the recommendation was taken without a view from the user, or "none". Each also sits in a Decided: line under the requirements it shapes.}}

## Out of scope

{{fill: one line per item, with the reason}}

## Later

{{fill: what comes after this version, or "none"}}

## Assumptions and risks

{{fill: what we believe but haven't proven, and what could make this fail, or "none"}}

## Open questions

{{fill: easy-to-undo questions only, each with its default, or "none". Each default also sits in a Decided: line, marked default, under the requirements it shapes. A hard-to-undo question here keeps the status draft.}}

## Related

{{fill: other PRDs and the order to build them, and the code areas this touches, by module or concept, or "none"}}
