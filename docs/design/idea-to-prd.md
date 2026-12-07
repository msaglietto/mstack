# Design: idea-to-prd

Status: built. First real run: one idea through brainstorm, 4 grill rounds, restate and 2 approved PRDs; it led to the question-tool rule. Not yet built by `deliver-prd`. Where this document and the skill differ, the skill wins.

## Goal

I have a rough idea for a feature in a project. The agent helps me find the best version of it, questions me until nothing is left assumed, and writes one or more PRDs that `/deliver-prd` can take without coming back to me. I stay for the whole session. At the end I get PRD files in the repo and the exact `/deliver-prd` command to run.

## Why

`deliver-prd` needs a PRD that is ready to build: every requirement has an id and can be shown true or false, scope is fixed, and the hard decisions are made. After its checkpoint nobody answers questions, so a hard-to-undo question left open in the PRD parks a task. Today I write those PRDs by hand, or with tools that aim at something else:

- Product brainstorms give options, but stop before the details that a build needs.
- Grill-style interviews settle the details, but start from an idea that is already chosen, and end in conversation, not a file.
- Product PRD templates are written for people: segments, value propositions, key results. They don't give requirement ids or a way to check each requirement.

The missing piece is one session that goes from idea to options to decisions to a PRD shaped for `deliver-prd`.

## Pieces

| Piece | What it does |
|---|---|
| `skills/idea-to-prd/SKILL.md` | New, user-invoked: `/idea-to-prd <idea, or a path to a file that describes it>`. |
| `skills/idea-to-prd/templates/prd.md` | The PRD shape. |
| `skills/idea-to-prd/templates/notes.md` | The session notes, so a long session survives a compaction. |
| `deliver-prd` | Unchanged. It reads the PRDs this skill writes. |

It calls no other skill at runtime. The ideas from other projects are folded in (see Credits in the README).

## Flow

Each step ends with a condition.

1. **Intake.** Read the idea and the repo: README, docs, existing PRDs in `docs/prd/`, ADRs, glossary, and the code areas the idea touches. Facts from the repo are the agent's job; subagents look them up. Write the problem in one line: who has it, what they are trying to do, and why now. Decide if the idea is already concrete (a named feature, a known user, a reason). If so, skip step 2 and say so.
2. **Brainstorm** (skippable). Work out 6 to 9 options from three angles: product (value to the user), design (the experience), engineering (what the code already makes cheap or hard). Use lenses to push past the obvious: much simpler, the opposite, a different user, combined with something that exists. Each option has a name, one line, why it is worth it, its riskiest assumption, and a rough size. The 4 strongest go in one multi-select question, the recommended one first, with up to 3 questions only I can answer (who it is for, what success looks like, what limits it) in the same call. The ones left out are named in one line. I pick, combine or reject.
3. **Grill.** Questions in rounds until every decision is settled. See Grill.
4. **Restate.** A short block: outcome, users, success, first version, not doing, the hard decisions. I confirm with an explicit yes.
5. **Split.** One PRD, or several when parts can ship and be useful on their own. `deliver-prd` splits PRDs into tasks itself, so this never splits into tasks.
6. **Write.** One file per PRD at `docs/prd/<name>.md`, from the template. The name is per PRD, not the notes slug. An existing file is never overwritten, unless I gave it as the PRD to revise.
7. **Approve.** Show each PRD, with its `Decided:` lines, defaults taken, out of scope and open questions, and ask for approval. Changes go in now, since `deliver-prd` never edits a PRD. A change that opens a decision goes back to the grill until no branch is open, and I see the changed PRD again. A changed decision goes into every PRD it shapes, and an approved PRD it changes goes back to draft. A PRD already handed off is never edited: the change is dropped or goes in a new PRD that builds after it. Only a yes to the PRD as it stands sets `approved <date>`.
8. **Hand off.** Print the exact `/deliver-prd docs/prd/<a>.md docs/prd/<b>.md` command, in order, with only approved PRDs whose earlier PRDs are approved too, and none handed off before. `deliver-prd` does not read the status line, so a draft in the command would be built. Do not start it: `deliver-prd` is user-invoked, and I choose when to walk away. Do not commit unless I ask. The notes stay at the approve step while a PRD is draft.

## Grill

The decisions form a tree: each one opens the ones that hang off it. A round asks every question whose prerequisites are settled, through the question tool, at most 4 per call, each with the recommended answer first. Without a question tool, the round is plain text, numbered, worded so "yes" takes the recommendation. The first real run used plain text for the brainstorm, and I had to ask for the question tool; every choice goes through it now. A question that depends on another open question in the same round waits for the next round.

The tree has to visit these branches, where they apply:

- users and the problem, and how success is measured
- the first version: in, later, not doing
- behaviour, including empty, error and limit cases
- data: what is stored, its shape, migrations of existing data
- interfaces: UI, API, CLI, file formats
- access: auth, permissions, privacy, security
- dependencies: new libraries, paid services
- rollout: flags, existing users, deploy
- checks: how each requirement can be shown true or false, and where (the highest test seam that works)

Two kinds of decision:

- **Hard to undo** (the same list as `deliver-prd`: data model or migration, a public API or file format, a new paid service or dependency, auth, security, deleting data). The grill does not end while one is open. An open one would park a task in `deliver-prd`.
- **Easy to undo.** If I don't care, the agent takes its recommendation and the PRD lists it under Defaults taken.

Every settled decision, easy or hard, also goes in a `Decided:` line under each requirement it shapes. A task gets only its requirements' excerpt. Without the line it would park on a settled hard decision, or quietly decide an easy one the other way.

The agent pushes back. A weak option, a scope that grows, or a requirement that cannot be checked gets said plainly.

The grill ends when no branch is left open and the agent could write down my answers to its next few questions before asking. If it stops converging, the agent says what seems missing, and I choose to step back or end. Ending writes no PRD.

Decisions go in the PRD, in its Decisions section, with the reason. No ADRs: `deliver-prd` and its tasks write ADRs for the decisions they make.

## The PRD

Shaped for `deliver-prd`, not for a product review. Lean: a short PRD with checkable requirements beats a long one.

- **Status:** `draft` or `approved <date>`.
- **Summary:** what, for whom, why now.
- **Problem:** who, what they do today, what hurts.
- **Success:** how we will know it worked after it ships.
- **Id:** 2 to 4 capital letters, unique among the PRDs in `docs/prd/`.
- **Requirements:** `<PRD id>-R1`, `<PRD id>-R2`, ... The prefix keeps ids unique when `deliver-prd` takes several PRDs, since its task table lists requirement ids without the PRD. Each is one observable behaviour and a `Check:` line in `deliver`'s form: what is checked, how, the threshold, and where. Under each requirement, one `Decided:` line per settled decision it rests on. Ids are stable once approved: never renumber, never reuse. Before the first approval, a dropped requirement is deleted.
- **Decisions:** what was settled, why, and whether it is hard to undo.
- **Defaults taken:** easy-to-undo points where the agent's recommendation was taken.
- **Out of scope:** each with a reason.
- **Later:** what comes after the first version.
- **Assumptions and risks.**
- **Open questions:** easy-to-undo only. With any hard-to-undo question open, the PRD stays `draft`.
- **Related:** other PRDs and the order to build them, and the code areas it touches, by name.

A task session in `deliver-prd` reads only the excerpt for its requirements. So every requirement must make sense without the conversation, and the `Decided:` lines carry every settled decision with it, easy or hard, and the defaults of open questions.

## Notes file

`~/.local/state/mstack/ideas/<repo>/<slug>/notes.md`, outside the repo, like `deliver-prd`'s progress folder. It holds the current step, the problem line, the options and the pick, the settled and open decisions with their reasons, the confirmed restate with the agreed requirements, and each PRD's path, id, scope, status and hand-off date. A PRD's path and id are written before its file, so a resume never makes a second copy. Updated after each step and each grill round. `/idea-to-prd resume [<slug>]` continues from it.

## Not doing

- Market research, pricing, positioning. The pm-skills plugins cover those.
- Splitting into tasks. That is `deliver-prd`'s plan step.
- Starting `deliver-prd`. I start it.
