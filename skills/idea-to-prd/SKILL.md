---
name: idea-to-prd
description: Turn a rough feature idea into one or more PRDs that deliver-prd can build, by brainstorming options, questioning the user in rounds until every decision is settled, and writing checkable requirements.
disable-model-invocation: true
argument-hint: "<idea, or a file that describes it> | resume [slug]"
---

You take a rough idea for a feature in this repo and turn it into PRDs that `/deliver-prd` can build without asking anyone. First you find the best version of the idea with the user. Then you question the user until nothing is left assumed. Then you write the PRDs, get them approved, and give the user the `/deliver-prd` command.

The user is here for the whole session. Decisions are theirs. Facts about the repo are yours: look them up, never ask for them.

## Rules

- Never write code. The output is PRD files and the notes file.
- Never start `/deliver-prd`. The user starts it.
- Never commit, unless the user asks.
- Be honest, not agreeable. Say plainly when an option is weak, when the scope grows past what the user said they wanted, or when a requirement can't be checked.
- Every choice the user makes goes through the question tool the harness provides (`AskUserQuestion` in Claude Code): the brainstorm, every grill round, the restate, the split and approval. Never write options as a list or table for the user to answer by letter. See Asking.

## Modes

- `/idea-to-prd <idea>`: the idea as text, or a path to a file that describes it (notes, an issue, a draft PRD).
- `/idea-to-prd resume [<slug>]`: continue from a notes file. Without `<slug>`, list the folders under `~/.local/state/mstack/ideas/<repo>/` and ask which one. Read `notes.md` and continue at its `Current step`.

## Notes file

`~/.local/state/mstack/ideas/<repo>/<slug>/notes.md`, outside the repo. `<repo>` is the repo's folder name. `<slug>` is a short name for the idea, in lowercase with dashes. If that folder exists, pick another slug; only `resume` reuses one. Build it from `templates/notes.md` in this skill's folder. Update it after every step and every grill round, so a compaction or a new session loses nothing. Keep one `Current step:` line near the top and update it in place.

## Flow

Each step ends with a condition. Do not move on until it is true.

1. **Intake.** Read the idea. Read the repo: README, docs, PRDs in `docs/prd/`, ADRs, the glossary, and the code areas the idea touches. Use subagents for wide searches and keep only their conclusions. Write the problem in one line: who has it, what they are trying to do, and why now. Mark what you are guessing.
   Then decide if the idea is concrete: it names a feature, the user it is for, and the reason. If it is, say that you skip the brainstorm and why, and go to step 3. The user can ask for options anyway.
   Done when the notes file exists with the problem line and the repo facts that matter.

2. **Brainstorm.** Work out 6 to 9 options. Mix three angles:
   - product: what the user gets, and why they would care
   - design: the experience, the flow, what the user sees
   - engineering: what the code already makes cheap, what it makes hard, data you already have

   Push past the first idea with lenses. Use the ones that fit: a much simpler version, the opposite, a different user, combined with something the product already does, no limits.
   Each option has a name, one line, why it is worth doing, its riskiest assumption, and a rough size (one PR, a few PRs, many). Ground the engineering ones in the repo: name the modules involved.
   Then ask, in one question-tool call:
   - The direction, `multiSelect`, so options can be combined: the 4 strongest options, your recommendation first. Each description holds the one line, why it is worth doing, its riskiest assumption and its size. Before the call, say in one line which options you dropped and why, so the user can ask for one by typing it.
   - Up to 3 questions only the user can answer and you can't guess well: who it is for, what success looks like, what limits it (time, cost, tech). Your guess is the recommended option.

   If they reject all, ask what was missing and give a new set.
   Done when the user picked a direction and it is in the notes.

3. **Grill.** Question the user in rounds until every decision is settled. See Grill.
   Done when no branch is open and you could write down the user's answers to your next few questions before asking them.

4. **Restate.** Write back what you now think the user wants, in their words where you can:
   - Outcome
   - Users
   - Success
   - First version
   - Not doing
   - Hard decisions, one line each

   Send the restate as a message, then ask for an explicit yes with the question tool: yes as written, yes with changes, or step back. "Sounds good", "whatever you think" or "sure" typed as an answer are not a yes: ask what they would change, or offer two concrete choices. Fold in corrections and restate. If a correction opens a decision, go back to step 3 for that branch and the ones that hang off it, until none is open, then restate again.
   Write the confirmed restate in the notes, with the requirements you agreed and their checks, so the PRD can be written from the notes alone.
   Done when the user said yes.

5. **Split.** One PRD, unless parts can ship and be useful on their own. Then one PRD per part, with the order between them and the scope of each, in the notes. Never split into tasks: `deliver-prd` does that. If one PRD has more than about 15 requirements, propose a split.
   Done when the user agreed to the PRD list, or there is one PRD.

6. **Write.** One file per PRD at `docs/prd/<name>.md`, from `templates/prd.md`. `<name>` is a short name for that PRD, in lowercase with dashes. It is not the notes slug, since one idea can give several PRDs. Before creating each file, write its path and id in the notes. A file the notes already list belongs to this session: on resume, check it and finish it, don't make a second one. Any other existing file: pick another name, unless the user gave that file as the idea to revise. A revised PRD that is already approved, committed, or built from by `deliver-prd` keeps its ids, whatever its status line says. One that is not gets an `Id:` line and prefixed ids now, if it lacks them. Fill every `{{fill: ...}}` slot. A section with nothing to say gets "none". Check with `grep -n '{{fill:' docs/prd/<name>.md` and fix every hit. Write the status as `draft`. See The PRD.
   Done when every PRD file exists with no `{{fill:` left.

7. **Approve.** Show each PRD: its path, its summary, its requirements with their `Check:` and `Decided:` lines, Defaults taken, Out of scope, and Open questions. Ask for approval with the question tool.
   Put every change the user asks for into the file now, since `deliver-prd` never edits a PRD. If a change opens a decision, go back to step 3 for that branch and the ones that hang off it, until none is open. Then check the `Check:` and `Decided:` lines again, show the changed parts, and ask again. Set the status line to `approved <date>` only after a yes to the PRD as it now stands.
   Write each change into the notes' Restate and requirements too.
   A changed decision goes into every PRD it shapes. Set each other PRD it changes back to `draft`, and get its approval again. Never edit a PRD the notes mark `handed off`: `deliver-prd` already planned from it. If a change touches one, say so and let the user choose: drop the change, or put it in a new PRD that builds after the handed-off one.
   A PRD with a hard-to-undo open question stays `draft`. On resume, grill that question before asking for approval.
   Done when each PRD is approved, or the user chose to keep it `draft`.

8. **Hand off.** Give the exact command, with the PRDs in build order:

   ```
   /deliver-prd docs/prd/<a>.md docs/prd/<b>.md
   ```

   Put in only approved PRDs whose earlier PRDs in the build order are approved too, and that were not handed off before. `deliver-prd` does not read the status line, so a `draft` PRD in the command would be planned and built, and a PRD handed off twice would be planned twice. Name each PRD left out and why. If none is ready, give no command. Mark each PRD in the command as `handed off <date>` in the notes. If an earlier PRD in the build order was handed off in an earlier command, say to run this command only after that run's PRs have merged.
   If the PRDs are not committed, say so. `deliver-prd` reads them from the checkout it runs in.
   Set `Current step: done` in the notes only when every PRD is approved. Otherwise leave it at `7 approve`, so `resume` picks up the draft PRDs.

## Grill

The decisions form a tree. Each decision opens the ones that depend on it. The frontier is every open decision whose prerequisites are all settled.

Ask the whole frontier in one round, with the question tool. A call holds at most 4 questions, so a bigger round is several calls, one after another. Each question:
- has 2 to 4 options, your recommended answer first, its label ending in `(Recommended)`
- gives each option's cost or reason in its description
- says `hard to undo` in the question text when it is

Wait for the answers. Write them in the notes. Then work out the new frontier and ask the next round. A question that depends on another question still open in the same round goes in a later round.

When a question needs a fact from the repo, find it yourself, with a subagent for wide searches. Don't hold the round for it: ask the questions that don't depend on that fact now.

The tree must visit each of these branches that applies:

- users and the problem, and how success is measured after release
- the first version: what is in, what comes later, what is not done
- behaviour, including empty, error and limit cases
- data: what is stored, its shape, changes to existing data
- interfaces: UI, API, CLI, file formats, messages
- access: who can do what, auth, privacy, security
- dependencies: new libraries, paid services, other teams
- rollout: flags, existing users and data, deploy
- checks: how each requirement can be shown true or false, and where. Prefer the highest test seam the repo already has.

Sort each decision:

- **Hard to undo:** data model or migration, a public API or file format, a new paid service or dependency, auth, security, deleting data. The grill does not end while one is open. `deliver-prd` parks any task that meets one.
- **Easy to undo:** naming, a local structure, an internal default, a UI detail. If the user has no view, take your recommendation and list it under Defaults taken.

If the rounds stop converging (the same branch reopens, or after several rounds you still can't guess the answers), stop asking. Say what seems to be missing underneath, and let the user choose: step back to the problem or the brainstorm, or end here. Ending keeps the notes at `3 grill` for `resume` and writes no PRD. If the grill was reopened from step 4 or 7, ending keeps the notes at that step, the PRDs stay `draft`, and the open decision is in the notes.

## Asking

- The question tool takes at most 4 questions per call and 2 to 4 options per question. The user can always type their own answer.
- Context that doesn't fit in a question or its option descriptions (the restate, a PRD summary, a repo fact a question depends on) goes in a short message just before the call. In T3 Code, mid-turn, send it with `send_to_user`.
- Without a question tool (for example Codex outside Plan mode), ask in plain text instead: number each question, and give your recommended answer worded so "yes" takes it.

## The PRD

The reader is `deliver-prd` and its task sessions, not a product review. A task session reads only the excerpt for its requirements, so each requirement must make sense without this conversation. Keep it short. Plain words.

- Each PRD has a short id: 2 to 4 capital letters from its name, unique among the PRDs in `docs/prd/`. Write it on the `Id:` line.
- **Requirements** have ids `<PRD id>-R1`, `<PRD id>-R2`, ... in one sequence across the PRD, so ids stay unique when `deliver-prd` takes several PRDs. Each is one behaviour someone can observe, written as a claim that can be false. Each has a `Check:` line in the form `deliver` uses for a success check: what is checked, how, the threshold that counts as a pass, and where (a test at a named seam, a command and its output, a UI path and what it shows). "Fast", "clean" and "easy" are not requirements until they have a number or a test.
- Under each requirement, one `Decided:` line per settled decision it rests on, easy or hard to undo, including defaults taken and the default of each open question (marked `default`). It states the outcome, for example `Decided: exports are stored as files in object storage, not in the database`. `deliver-prd` gives a task session only the excerpt for its requirements. Without the line, the session would park on a hard question already settled, or quietly decide an easy one the other way.
- Never renumber or reuse an id once the PRD has been approved. A requirement dropped after that stays, marked `dropped: <reason>`. Before the first approval, delete a dropped requirement.
- **Decisions** give each settled decision, its reason, and `hard to undo` where it is. Each one also sits in a `Decided:` line under every requirement it shapes.
- **Out of scope** gives each item with a reason. It is often the most useful part.
- Name code areas by module or concept, not by file path. Paths go stale.

## Done

- The PRDs are in `docs/prd/`, approved or knowingly `draft`, with no `{{fill:` left.
- No hard-to-undo question is open in an approved PRD, and every settled decision sits in a `Decided:` line under the requirements it shapes.
- The user has the `/deliver-prd` command with only the ready PRDs, or knows why there is none.
- The notes file says `Current step: done`, or `7 approve` while a PRD is still `draft`.
- Or the user ended a grill that did not converge: the notes at the step it ran from, and no PRD approved past the open decision.
