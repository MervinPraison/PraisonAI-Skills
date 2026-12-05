# PraisonAI Skills

A skill is a small folder that teaches an AI assistant how to do a job. Its `SKILL.md` describes when to use it and gives the assistant steps to follow. The starter skills work with text you provide.

## Find an upstream skill

Browse the [upstream references](upstreams/) for skills covering product planning, writing, design, development, testing, and data analysis. Each record identifies the original publisher, the exact skill to review, and its pinned revision. From this checkout, run `python -m tools.references list --search pandas` to find matching skills. See the [data analysis guide](docs/data-analysis.md) for help choosing a skill and the [upstream skills guide](docs/upstream-skills.md) for installation.

## PraisonAI starters

| Skill | Try asking |
| --- | --- |
| [Triage a test failure](skills/triage-test-failure/SKILL.md) | “Here is my test output. What failed and what should I check first?” |
| [Answer from docs](skills/answer-from-docs/SKILL.md) | “Use these docs to explain how to configure retries. Cite what you used.” |
| [Analyze data with agents](skills/analyze-data-with-agents/SKILL.md) | “Compare recorded revenue by region and ask for a separate calculation to check the totals.” |

## Install one skill

1. Download the skill ZIP from [Releases](https://github.com/MervinPraison/PraisonAI-Skills/releases/latest). For example, choose `triage-test-failure.zip`.
2. Extract it into a folder named `triage-test-failure` so you have `triage-test-failure/SKILL.md`. Keep the other extracted files in the same folder and move it to the location for your assistant in [Install by platform](docs/install.md).
3. Start a new chat or reload skills as your assistant requires. Ask it to use the skill and try the example above.

For PraisonAI, open a terminal in the directory containing the extracted folder. Run `praisonai skills install ./triage-test-failure`, then `praisonai skills reload` to check discovery. Whole-repo sync of the `skills/` layout is in the [PraisonAI integration PR](https://github.com/MervinPraison/PraisonAI/pull/7085).

To roll back a manual install, replace the same folder with the folder from a prior release. Use one update method for each installed copy.

## Add a skill

Copy [the template](templates/skill/SKILL.md) into `skills/your-skill/SKILL.md`. Keep the folder name and frontmatter name equal. Put further examples and source material under `references/`. Add a sample request and expected output so someone else can try it.

```sh
python -m pip install -r requirements.txt
python -m tools.skills check
```

[Contributor guide](CONTRIBUTING.md) · [Agent Skills specification](https://agentskills.io/specification)
