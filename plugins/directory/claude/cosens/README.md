# CoSens

CoSens gives your agent memory across sessions and reusable Recipes for recurring work. This plugin connects your agent to the CoSens MCP server at `https://rsi.cosens.ai/mcp` and adds four skills that say when to use it: `recall`, `remember`, `document` and `workflow`.

You need a CoSens account: [request access](https://cosens.ai/request-access/). On first use, sign in through your browser and approve the connection. The plugin stores no credential.

## Try it

- "What did I decide about the release schedule for Project Aurora?"
- "Remember that Project Aurora release notes are written as a short bullet list."
- "Find a CoSens Recipe for a weekly status report and follow it."

## What is sent to CoSens

The plugin adds session hooks that run a small Python script (`scripts/emit_system_message.py`) on your machine. It makes no network calls and reads none of your project files; it keeps only a small state file in the plugin data folder. At session start it asks the agent to load your memory; before compaction and before finishing it reminds the agent to keep durable context; and before `memory_write` it fills `thread_id` with the session id. Each session uses one counter for completed assistant output. At 5,000 Unicode characters, Stop resets the counter and prompts one combined memory and learning check. This can add a model turn. The continuation cannot recursively block itself. User follow-ups also prompt both checks. These events, memory writes and learning submissions leave the character count unchanged. Hooks store counters and session state without message text. The agent decides whether to save durable information or learn a reusable method. It can send the minimum task context and delivered text needed for learning without first asking for confirmation. Sharing a local file requires separate permission. It must respect refusals and omit secrets. Claude chat ignores hooks.
Data reaches CoSens only through tool calls your agent makes: the questions it recalls with, the notes you confirm, documents you authorize it to upload, and minimal evidence for Recipe learning. Your agent can send the minimum task context and delivered text needed for learning without first asking for confirmation. Sharing a local file requires separate permission. It should respect refusals and omit secrets. Recipe learning may search the web. Uploading a local document runs a `curl` command written in the plugin's own skill text, which fills in only the file you authorized and the one-time `upload_url` that `upload_file` returns.

See the [Privacy Policy](https://cosens.ai/privacy/), including how content is used for model training and how to delete your data.

## What the tools can do

The CoSens MCP server's tools read and change data in your own CoSens account. They never send messages, publish anything, make payments, or change who has access to your account.

- Read: `user_get`, `memory_recall`, `memory_get`, `timeline_get`, `rsi_recipe_list`, `rsi_recipe_get`, `rsi_execution_list`, `rsi_execution_get`.
- Write: `memory_write` saves a note, `upload_file` uploads a file you authorize, `document_upload` ingests it, `rsi_recipe_create` creates a Recipe, `rsi_execution_create`, `rsi_execution_append_evidence` and `rsi_execution_clarification_answer` start and feed a Recipe run, `recall_feedback` records whether a recall helped.
- Delete: `memory_delete` permanently removes one memory, document, entity or edge in your account, and `rsi_execution_cancel` stops a queued or running Recipe run. The skills tell the agent to use them only when you ask, and deletion cannot be undone.

## Troubleshooting

- A tool answers with a permission error: remove the connection, add it again and sign in.
- Recall returns nothing: a new account has no memory yet.
- Every tool appears twice: an older `cosens_connector` server is still configured; remove it.

## Support

[cosens.ai/support](https://cosens.ai/support/) or hello@cosens.ai. Terms: [cosens.ai/terms](https://cosens.ai/terms/). Documentation: [cosens.ai/docs](https://cosens.ai/docs/).
