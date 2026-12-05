# Install by platform

Keep each copied folder named exactly as it appears under `skills/`. Start at project scope when your host offers it. Use your platform's normal permission prompts.

| Assistant | Where to put the folder |
| --- | --- |
| PraisonAI | `praisonai skills install ./<skill-name>`. Use `praisonai skills reload` to check discovery. |
| Claude Code | Project `.claude/skills/`. See [Claude Code skills](https://code.claude.com/docs/en/skills). |
| Cursor / Grok Build Agents Window | Project `.agents/skills/` or `.cursor/skills/`. See [Grok Build skills](https://docs.grok.com/build/agents-window/skills). |
| Grok Build Terminal UI | Project `.grok/skills/` or a configured skills path. See [Grok Build skills](https://docs.grok.com/build/agents-window/skills). |
| Gemini CLI | Project `.gemini/skills/` or `.agents/skills/`. Trust the project through Gemini CLI when prompted, then check with `gemini skills list`. [Gemini CLI skills](https://geminicli.com/docs/cli/skills/) |
| Google Antigravity | Project `.agents/skills/`. See [migration and skill locations](https://antigravity.google/docs/cli/gcli-migration/). |
| OpenClaw | Run `openclaw skills install ./<skill-name>` with the extracted folder, then check with `openclaw skills list`. [OpenClaw skills](https://docs.openclaw.ai/tools/skills) |
| Hermes Agent | Copy to `~/.hermes/skills/` or use its native GitHub path installer. See [Hermes skills](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills). |
| Codex | Project `.agents/skills/`. See [Codex skills](https://developers.openai.com/codex/skills). |
| Gemini Apps | Upload a single skill ZIP via the native skill upload flow. See [Gemini Apps skills](https://support.google.com/gemini/answer/17094296?hl=en). |

These paths are based on host documentation. See [verification status](compatibility.md) for the scope of our checks. OpenCloud is a potential MCP connector provider. A generic skill import path for OpenCloud still needs verification.

### GitHub CLI

Recent GitHub CLI builds offer `gh skill install` in preview. Choose the host explicitly and pin the skill version. GitHub CLI writes its own tracking metadata to the installed copy. Use its update flow for that copy. [GitHub CLI skill install](https://cli.github.com/manual/gh_skill_install)
