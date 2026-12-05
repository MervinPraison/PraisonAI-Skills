# Install by platform

Keep each copied folder named exactly as it appears under `skills/`. Start at project scope when your host offers it. Use your platform's normal permission prompts.

| Assistant | Where to put the folder |
| --- | --- |
| PraisonAI | From the directory containing the extracted skill, run `praisonai skills install ./triage-test-failure`. Use `praisonai skills reload` to check discovery. |
| Claude Code | Project `.claude/skills/`. See [Claude Code skills](https://code.claude.com/docs/en/skills). |
| Cursor / Grok Build Agents Window | Project `.agents/skills/` or `.cursor/skills/`. See [Grok Build skills](https://docs.grok.com/build/agents-window/skills). |
| Grok Build Terminal UI | Project `.grok/skills/` or a configured skills path. [Grok Build terminal skills](https://docs.grok.com/build/features/skills-plugins-marketplaces) |
| Gemini CLI | Project `.gemini/skills/` or `.agents/skills/` if you have eligible Gemini CLI access. Trust the project and check with `gemini skills list`. New individual users can use Antigravity. [Gemini CLI skills](https://geminicli.com/docs/cli/skills/) · [Google transition notice](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/) |
| Google Antigravity | Project `.agents/skills/`. In the CLI, run `/skills reload` to reload the discovery list. [Antigravity skills](https://antigravity.google/docs/skills/) |
| OpenClaw | Run `openclaw skills install ./triage-test-failure` with the extracted folder. Check `openclaw skills list` in the same local profile and agent workspace. [OpenClaw skills CLI](https://docs.openclaw.ai/cli/skills) |
| Hermes Agent | In a Git project, copy the folder to `.agents/skills/`. Review the project skills, run `hermes skills trust` there, then check `hermes skills list`. For a personal install across projects, use `~/.hermes/skills/`. [Hermes project skills](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills#project-local-skills) |
| Codex | Project `.agents/skills/`. See [Codex skills](https://developers.openai.com/codex/skills). |
| Gemini Apps | On Gemini web, open **Customize → Skills → Create → Upload** and choose the extracted `SKILL.md` for either starter. Keep the other release files for reference. For updates or rollback, use **Replace skill**. [Gemini Apps import](https://support.google.com/gemini/answer/18977944?hl=en) |

These paths are based on host documentation. See [verification status](compatibility.md) for the scope of our checks. OpenCloud is a potential MCP connector provider. A generic skill import path for OpenCloud still needs verification.

### GitHub CLI

GitHub CLI 2.90.0 and later offer the preview `gh skill install` command. Choose the host explicitly and pin the source commit. Use GitHub CLI for subsequent updates to copies it installed. [GitHub CLI skill install](https://cli.github.com/manual/gh_skill_install)
