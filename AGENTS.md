# PraisonAI Skills

- Add one folder under `skills/` per skill. Keep its `name` equal to the folder name.
- Use standard Agent Skills frontmatter and describe when a skill helps. Keep first-party starter skills usable with supplied text or files.
- Put optional examples and longer instructions under `references/` or `assets/`. Use relative paths inside the skill. Keep credentials, platform grants, and installer tracking metadata out of skill source.
- Run `python -m tools.skills check` and `python -m unittest discover -s tests` before committing.
- Check client-native installation in an isolated profile before recording runtime support. Cite the tested client version and scope.
- Keep upstream references in `upstreams/`, with a full reviewed commit, exact skill path and license evidence. Stage upstream files only on explicit request and keep upstream code out of the repository and release archives.
