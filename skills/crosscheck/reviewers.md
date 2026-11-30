# Reviewer models

Crosscheck and verify-changes use exactly these models. Edit this file when models change.

| Provider | How to reach | Model | Options |
| --- | --- | --- | --- |
| OpenAI | T3 `delegate_task`, providerInstanceId `codex` | `gpt-6.2-sol` | reasoningEffort `high` |
| Google | T3 `delegate_task`, providerInstanceId `antigravity` | `gemini-4-neon` | thought_level `high` |
| Anthropic (own provider when the author is Claude) | native fresh subagent | the session's model (inherit; don't set one) | none |

## Rules

- Use only the models in this table. Never pick another model because it looks stronger or newer, and never raise the effort above the one listed.
- If the listed model is not offered or fails to start, do not swap in another model from that provider. Record the provider as missing, with the reason.
- If the user names a model for this run, use that one and record it.
- The `delegate-*` CLIs (fallback reach) use their own default model. Record what they report.
