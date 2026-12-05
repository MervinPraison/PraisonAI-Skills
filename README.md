# PraisonAI Skills

A skill is a small folder that teaches an AI assistant how to do a job. Its `SKILL.md` describes when to use it and gives the assistant steps to follow. The starter skills work with text you provide.

| Skill | Try asking |
| --- | --- |
| [Triage a test failure](skills/triage-test-failure/SKILL.md) | “Here is my test output. What failed and what should I check first?” |
| [Answer from docs](skills/answer-from-docs/SKILL.md) | “Use these docs to explain how to configure retries. Cite what you used.” |

## Install one skill

1. Choose a skill above and download its folder from a tagged release. Keep `SKILL.md` and any supporting files together.
2. Put the folder in the location for your assistant in [Install by platform](docs/install.md).
3. Start a new chat or reload skills as your assistant requires. Ask it to use the skill and try the example above.

For PraisonAI, use `praisonai skills install ./triage-test-failure` with the extracted folder and `praisonai skills reload` to check discovery. Whole-repo sync of the `skills/` layout requires the PraisonAI release that adds collection support.

To roll back a manual install, replace the same folder with the folder from a prior release. Use one update method for each installed copy.

## Add a skill

Copy [the template](templates/skill/SKILL.md) into `skills/your-skill/SKILL.md`. Keep the folder name and frontmatter name equal. Put further examples and source material under `references/`. Add a sample request and expected output so someone else can try it.

```sh
python -m pip install -r requirements.txt
python -m tools.skills check
```

[Contributor guide](CONTRIBUTING.md) · [Agent Skills specification](https://agentskills.io/specification)
