# CoSens plugin

The official CoSens plugin for Claude and Codex. It connects your agent to CoSens through one MCP server, `https://rsi.cosens.ai/mcp`, and adds skills that tell the agent when to use it:

| Skill | What it does |
| --- | --- |
| `recall` | Looks up your past decisions, preferences, people and documents before substantial work. |
| `remember` | Saves a short, confirmed, durable decision or preference. |
| `document` | Uploads a long file you authorize so it becomes searchable memory. |
| `workflow` | Finds a reusable Recipe before a task and decides whether to learn reusable work. |

The answering Agent treats each Recipe as a candidate method. In its existing reasoning it checks scope, prerequisites and exclusions, then keeps its adoption action, reason and actual work consistent. A skipped Recipe does not stop the task. The workflow adds no applicability API, classifier or separate model request.

In Claude Code and Codex the plugin also adds session hooks: a memory bootstrap at session start, and a reminder to keep durable context before compaction and before finishing. Before `memory_write`, a hook fills `thread_id` with the session id, so memories from one session stay linked. Claude chat ignores hooks.

You need a CoSens account. [Request access](https://cosens.ai/request-access/).

## Install

The [CoSens Console](https://console.cosens.ai/) shows the steps for each client under **Connect an agent**.

### One command for Codex and Claude Code

```bash
curl -fsSL https://rsi.cosens.ai/api/agent/install | bash
```

CoSens serves this installer (source: `src/cosens_rsi/static/install-plugin.sh` in the CoSens RSI service). It runs the clients' own plugin commands shown below for every client it finds (`--target codex` or `--target claude` to pick one), then opens the browser to sign in (`--no-login` to skip). If an earlier CoSens installer was used on the machine, it first removes what that installer left, which would otherwise take the `cosens` name or duplicate the tools and skills. Every file it changes is copied, and every folder it removes is moved, into `~/.cosens-backup/<time>/`.

### Claude (web, desktop and Cowork)

1. Open **Customize → Plugins → Add → Add marketplace** and enter `PreSeen/cosens-plugin`.
2. Select **CoSens** and **Add**.
3. Open the plugin's **Connectors** tab and connect **cosens**. Sign in with your CoSens account and approve.

To install without the marketplace, download `cosens-claude-<version>.zip` from [Releases](https://github.com/PreSeen/cosens-plugin/releases) and use **Add → Upload plugin**.

A plugin added in Claude is saved to your account, so it also appears in Claude Code when you sign in with the same account.

### Claude Code

```text
/plugin marketplace add PreSeen/cosens-plugin
/plugin install cosens@cosens-plugin
```

Then run `/mcp`, select `plugin:cosens:cosens` and choose **Authenticate**.

### Codex

```bash
codex plugin marketplace add PreSeen/cosens-plugin
codex plugin add cosens@cosens-plugin
codex mcp login cosens
```

For example, after 2,000 assistant characters, a user correction prompts a joint check. The counter still holds 2,000 characters, so 3,000 more trigger the next check. The Agent may learn without asking first. It can save a durable preference, learn a reusable method, do both, or skip both. A reminder never submits evidence by itself.

Each session uses one counter for completed assistant output. At 5,000 Unicode characters, Stop resets the counter and prompts one combined memory and learning check. This can add a model turn. A continuation counts its visible reply but cannot block itself. If it reaches the threshold, the next normal Stop handles the pending check. User follow-ups also prompt both checks. These events, memory writes and learning submissions leave the character count unchanged. Hooks retain counters for up to 512 recently updated sessions without storing message text. Counting needs a host that provides last_assistant_message. Reminder counters may miss an event if state is unavailable or lock contention exceeds 0.5 seconds. Hooks skip input exceeding 8 MiB or two seconds, including thread ID rewrites. Skips produce diagnostics on stderr. The agent decides whether to save durable information or learn a reusable method. It may ask if uncertain and must respect refusals.

Clients without hooks rely on tool descriptions and the workflow skill. They cannot count unseen conversation text.

## Sign-in and the RSI tools

The plugin signs in with OAuth in the browser and stores no credential. The consent page lists what the connection may do: read and write your memory, upload documents, and read and create Recipes and runs in RSI. After you approve, both the Memory and the RSI tools work.

A connection authorized before RSI access was available holds Memory permissions only, and its RSI tools answer with a permission error. Remove the connector (or uninstall the plugin), add it again and sign in; the new connection asks for RSI access too.

Earlier CoSens installers registered a `cosens_connector` server with an API key. Keeping it next to the plugin shows every tool twice; the one-command installer above removes it.

## Check the connection

Ask the agent:

```text
Use CoSens to call user_get. Do not write memory.
```

## Chinese agent platforms

For WorkBuddy, Doubao and Qwen Work the same skills ship as the **Friday** plugin, pointing at the Friday MCP for China (`https://friday-rsi-cn.stardust-ai.com/mcp`). These packages carry no hooks and no CoSens wording. They are generated into `plugins/cn/`; `python3 scripts/build.py --zip` writes the upload archives to `dist/`. The brand, URLs and Chinese text are in `source/cn/brand.json`.

| Platform | Package | How it is used |
| --- | --- | --- |
| WorkBuddy | `plugins/cn/workbuddy/friday` (Claude plugin layout) | `codebuddy plugin marketplace add PreSeen/cosens-plugin`, then `codebuddy plugin install friday@friday-plugin` |
| Doubao | `plugins/cn/doubao/friday` | upload with the Doubao Dev CLI or the developer backend |
| Qwen Work | `plugins/cn/qwenwork/friday` | upload `connector/` and each skill as separate zips in the developer backend |

Sign-in needs OAuth with dynamic client registration on the China gateway, and each platform's callback URL on the redirect allow-list. Do not submit before both are live.

## Repository layout

```text
source/                          the only place to edit
  plugin.json                    name, version and descriptions for every client
  mcp.json                       the CoSens MCP server
  skills/  hooks/  scripts/  assets/
plugins/claude/cosens/           generated Claude plugin
plugins/codex/cosens/            generated Codex plugin
plugins/directory/               generated public-directory packages (no hooks)
.claude-plugin/marketplace.json  generated Claude marketplace
.agents/plugins/marketplace.json generated Codex marketplace
scripts/build.py                 generates the above; --check verifies, --zip builds the upload archive
```

After editing `source/`, run `python3 scripts/build.py` and commit the generated files. CI runs `python3 scripts/build.py --check`. To release, bump `version` in `source/plugin.json`, run `python3 scripts/build.py --zip`, and attach `dist/cosens-claude-<version>.zip` to a GitHub release.

The Memory skills and the hook script follow the Memory service's tool guidance; update them here when that guidance changes.

## Public directories

The packages under `plugins/directory/` are the ones submitted to the Claude and OpenAI plugin directories. The Claude directory package includes hooks. The OpenAI directory package has no hooks. `scripts/build.py --zip` also writes the OpenAI upload archive. The OpenAI review test cases are in `source/directory/codex-review.json`.

## License

Apache License 2.0. See [LICENSE](LICENSE).

## Support

Documentation: [cosens.ai/docs](https://cosens.ai/docs/). Privacy: [cosens.ai/privacy](https://cosens.ai/privacy/). Terms: [cosens.ai/terms](https://cosens.ai/terms/).
