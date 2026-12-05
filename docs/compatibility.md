# Compatibility status

The release tests verify source validation, archive contents, and reproducibility. The [install guide](install.md) links to each host's documented route.

Each check ran in an isolated profile on 2026-12-05.

| Assistant | Verified |
| --- | --- |
| PraisonAI candidate `eca53d21d` | Standalone SDK 1.8.9 and Code 0.2.6 wheels installed both skills and synced them from a full Git commit SHA. [Integration PR](https://github.com/MervinPraison/PraisonAI/pull/7085) |
| Codex CLI `0.172.0-alpha.2` | Discovered both skills from project `.agents/skills/`. |
| Gemini CLI `0.72.0` | Discovered and enabled both skills from `.gemini/skills/` in a trusted project. |
| OpenClaw `2026.12.3` | Installed both local folders with `openclaw skills install` and listed them as eligible in the workspace. |
| Hermes Agent `0.23.6` | Discovered both release skills in the home skills directory and in a trusted Git project with `.agents/skills/`. |

Model activation, GUI checks, and sign-in flows remain pending.

## Upstream provider checks

On 2026-12-05, all 37 catalog references were staged from their exact GitHub revisions. The live `status --all` run returned `current` for all 37. The offline Git fixture tests cover changed skill and license data, unrelated commits, missing paths, and a full-catalog check that reports partial failures.

| Host | Verified from a staged upstream folder |
| --- | --- |
| PraisonAI `4.8.7` / Code `0.2.6` | Installed and discovered all 37 catalog skills through the CLI and SDK in an isolated project. All 320 installed files matched their staged bytes. |
| Codex CLI `0.172.0-alpha.2` | Discovered all 37 catalog skills from `.agents/skills/` in a separate trusted project. |
| Gemini CLI `0.72.0` | Discovered all 37 catalog skills from `.gemini/skills/` in a separate trusted project. |
| OpenClaw `2026.12.3` | Installed Documentation Writer, Web Interface Guidelines, Frontend Design, and Supabase Postgres Best Practices locally and listed them as eligible. Live Gateway refresh requires a configured local profile. |
| Hermes Agent `0.23.6` | Listed Documentation Writer and Web Interface Guidelines as enabled after the isolated Git project was trusted. |

These checks covered staging, generation of the metadata index, and native installation or discovery. Model activation and the optional GitHub CLI preview installer remain unverified.
