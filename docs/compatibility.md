# Compatibility status

The release tests verify source validation, archive contents, and reproducibility. The [install guide](install.md) links to each host's documented route.

Each check ran in an isolated profile on 2026-12-05.

| Assistant | Verified |
| --- | --- |
| PraisonAI candidate | Installed both skills and synced them from a full Git commit SHA using standalone CLI wheels. |
| Codex CLI `0.172.0-alpha.2` | Discovered both skills from project `.agents/skills/`. |
| Gemini CLI `0.72.0` | Discovered and enabled both skills from `.gemini/skills/` in a trusted project. |
| OpenClaw `2026.12.3` | Installed both local folders with `openclaw skills install` and listed them as eligible in the workspace. |

Model activation, GUI checks, and sign-in flows remain pending.
