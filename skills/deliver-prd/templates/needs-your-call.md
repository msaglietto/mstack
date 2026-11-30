# Needs your call

## {{fill: short title of the question}}

- Kind: {{fill: parked task | ready task | lowered bar | new task | too big task}}
- Tasks: {{fill: task ids}}
- Question: {{fill: the question in plain words}}
- Options: {{fill: each option with its cost}}
- Recommended: {{fill: option and why}}
- Answer: (open)

The user writes the answer after `Answer:`. Only an answer that accepts a new or changed check approves it. Then set approved `yes` and mode `merge` in `tasks.md` and the brief. An edited check counts as approved as edited. A `ready` task is rerun in merge mode on its existing PR, from step 8. Unparking sets a task to `todo`.
