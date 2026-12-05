# Install an upstream skill

An upstream reference points to a skill maintained in its original GitHub repository. Each reference records the source directory, declared skill name, reviewed Git commit, tracking branch, and license evidence. The reference catalog contains metadata. Use `stage` to create a local review copy of a selected skill.

## Review one skill

Run these commands from the PraisonAI Skills repository after installing `requirements.txt`. Staging and status checks use Git and access the public upstream repository over HTTPS.

```sh
python -m tools.references list
python -m tools.references list --search postgres
python -m tools.references show documentation-writer
python -m tools.references status documentation-writer
python -m tools.references stage documentation-writer --output ../review-skills
```

`list` and `show` read the local catalog. Use `list --search` to match a skill name, publisher, or description. `status` and `stage` contact GitHub. `status` compares the selected directory and license evidence with the tracking branch. `current` means those files match. `update-available` gives you a `latest_commit` to review. `unavailable` can mean Git could not reach the source or the branch, skill, or license evidence is missing. Check the reason and retry before retiring an entry. Run `python -m tools.references status --all` to check the whole catalog in one pass. The command shares fetches across records from the same repository, writes JSON, and exits with code 1 if any reference is unavailable. Status checks leave pins and installed copies intact.

`stage` copies the pinned skill folder byte for byte into `../review-skills/documentation-writer/`. It requires portable frontmatter and local links that resolve within the selected folder from `SKILL.md`. It rejects executable files, script directories, and host-specific directives such as tool grants, hooks, and dependency installers. Read the instructions and supporting files before installing. They can still ask the assistant to run commands when you use the skill. Git fetches a shallow repository snapshot. The file and size limits apply to the selected staged folder.

The staged folder uses the skill's declared name. Vercel's `react-best-practices` becomes `vercel-react-best-practices/`. Three links in its generated `AGENTS.md` point to files in `rules/`. Use the files there if a link fails. Check the pinned license evidence shown by `show`. Repository-level license and notice files outside the skill folder remain at the source. Include any required notices when sharing a copy. [Agent Skills specification](https://agentskills.io/specification) · [Vercel reference](../upstreams/react-best-practices.json)

## Install the reviewed folder

For PraisonAI, open the project where you use the assistant and pass the full path to the reviewed folder.

```sh
praisonai skills install /path/to/review-skills/documentation-writer
praisonai skills reload
praisonai skills search '^documentation-writer$'
```

`reload` checks discovery from a fresh CLI process. Restart any active session after replacing a skill. `search` shows the discovered path, which helps if a project copy shadows a user copy. In Python, use `Agent(skills=SkillsConfig(dirs=["/path/to/review-skills"]))` with `Agent` and `SkillsConfig` from `praisonaiagents` to opt in to that directory.

For another host, keep the whole `documentation-writer/` folder together. The paths in the table are relative to the project where you use the assistant.

| Host | Install and check discovery |
| --- | --- |
| Claude Code | Copy to `.claude/skills/documentation-writer/`. Check `/skills`, or run `/reload-skills` if needed. [Claude Code skills](https://code.claude.com/docs/en/skills) |
| Codex | Copy to `.agents/skills/documentation-writer/`. Check `/skills`, or start a new session if needed. [Codex skills](https://developers.openai.com/codex/skills) |
| Cursor or Grok Build Agents Window | Copy to `.agents/skills/documentation-writer/` or `.cursor/skills/documentation-writer/`. Check **Customize → Skills**. [Grok Build skills](https://docs.grok.com/build/agents-window/skills) |
| Grok Build Terminal UI | Copy to `.grok/skills/documentation-writer/` or a configured skills path. Check `/skills`. [Grok Build terminal skills](https://docs.grok.com/build/features/skills-plugins-marketplaces) |
| Gemini CLI | If you have eligible Gemini CLI access, copy to `.gemini/skills/documentation-writer/` or `.agents/skills/documentation-writer/` in a trusted project. Run `/skills reload` and check `/skills list`. New individual users can use Antigravity below. [Gemini CLI skills](https://geminicli.com/docs/cli/skills/) · [Google transition notice](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/) |
| Google Antigravity | Copy to `.agents/skills/documentation-writer/`. In the CLI, run `/skills reload`. [Antigravity skills](https://antigravity.google/docs/skills/) |
| OpenClaw | Run `openclaw skills install /path/to/review-skills/documentation-writer` and check `openclaw skills list --eligible` in the same agent workspace. [OpenClaw skills CLI](https://docs.openclaw.ai/cli/skills) |
| Hermes Agent | In a Git project, copy to `.agents/skills/documentation-writer/` or `.hermes/skills/documentation-writer/`. Review the project skills, run `hermes skills trust`, then check `hermes skills list`. [Hermes project skills](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills#project-local-skills) |

`.agents/skills/` is shared across several hosts. If you installed a skill there, check whether your other host discovers it before adding a second copy. PraisonAI's default discovery uses `.praisonai/skills/` and `.claude/skills/`. Use the PraisonAI install command or an explicit SDK path for a copy in `.agents/skills/`. See the [compatibility matrix](compatibility.md) for the scope of native tests.

## Optional installer recipes

From the provider checkout, print the optional GitHub CLI recipe for a reviewed reference.

```sh
python -m tools.references install-command documentation-writer --agent claude-code
```

Run the printed command in the target project's Git checkout with a current patched GitHub CLI that provides the preview `gh skill install` command. The native installer downloads the exact path and commit using its own checks. It adds tracking metadata to the installed `SKILL.md` and skips pinned installs during `gh skill update`. If it offers to switch repositories, retain the reviewed source to preserve the exact pin. Use `stage` when the source folder and declared name differ. [GitHub CLI install](https://cli.github.com/manual/gh_skill_install) · [GitHub CLI update](https://cli.github.com/manual/gh_skill_update)

If you use the skills.sh CLI, select the declared skill name or exact source directory. For a reproducible project install, use version `1.9.1` or later, review and commit `skills-lock.json` with the exact `commit` and `computedHash`, and use `skills install --frozen-lockfile`. A branch URL can move between installs, and `skills update` advances the tracked revision. [skills.sh CLI reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) · [Frozen lockfile pinning fix](https://github.com/vercel-labs/skills/releases/tag/v1.9.1)

## Update or roll back one skill

1. Locate the installed copy in the host and stage the new reviewed pin in a fresh review directory.
2. For a local copy, move the old folder to a backup outside every skills discovery path. Install the complete new folder through the same host path or installer. Replacing the whole folder removes files that upstream deleted.
3. Restart the host session and check discovery from the intended folder or workspace. If the update fails, restore the backup. You can also stage a prior pin from Git history if the publisher still serves that commit.

For a tool-managed copy, use the tool's pinned reinstall or lockfile flow. For GitHub CLI, back up and move the installed folder before running the new pinned recipe so resources removed upstream disappear locally. For skills.sh removal, use `skills remove <name>` to update its lock. Removing a catalog entry leaves installed copies intact.
