# Contribute a skill

Choose a repeatable task and write down what a useful answer looks like. Prefer a short skill that works with user-supplied inputs. List an optional connector by capability and explain how to proceed with the inputs the user can supply.

1. Copy the template, give it a lowercase hyphenated name, and write a specific description.
2. Write short steps, an expected output, and one case where the assistant should ask for more input.
3. Add any reusable reference files. Keep paths inside the skill folder. Record the source, revision, license, and attribution for reused material.
4. Run the commands below. Try the example in a clean client profile before claiming runtime compatibility.

```sh
python -m pip install -r requirements.txt
python -m tools.skills check
python -m unittest discover -s tests
python -m tools.skills build --output dist
```

The builder places each skill in its own ZIP. Each ZIP has `SKILL.md` at its root for clients that upload a single skill. Extract it under the matching folder name for clients that discover folders. `dist/SHA256SUMS` lists the archive hashes. A release pairs the files with the tagged source commit.

Default and MIT skills use the repository license when a skill has no license file. For another license, bundle `LICENSE`, `LICENSE.txt`, or `LICENSE.md`, or refer to the bundled filename in the `license` field. Keep filenames portable across operating systems. Optional scripts should document an explicit interpreter command because ZIP extraction gives files regular read/write permissions.

Build outside the source tree. If you remove or rename a skill, use a fresh output folder such as `--output dist-next` to avoid mixing old and new archives.

## Reference an upstream skill

Copy one record in `upstreams/` and give it its own ID. Use the original publisher's public GitHub repository, exact skill directory, declared skill name, full reviewed commit, tracking branch, and pinned license evidence. Verify that the commit appears in the publisher's branch history or a release tag. A fork, mirror, or popularity listing can help find a skill. Follow it back to the publisher before adding it.

Use a title people can recognize and a short description that says what the skill helps them do. The offline search matches both fields and the publisher. Name a specific framework or major version when the source guidance depends on it.

Review `SKILL.md`, supporting files, license and notices at that commit. Keep dependencies within the selected folder or document requirements such as a project's test runner. If the workflow needs executable helpers, host-specific directives, or moving downloads, hold it for separate review. Stage the record into `../review-skills` and check native discovery on at least one supported host. Run the same offline checks as for a first-party skill. The build writes the reference metadata into `dist/references.json`.

Run `python -m tools.references status --all` when reviewing updates. For `update-available`, inspect the proposed source and license changes, set `commit` to the reviewed `latest_commit` in a local working tree, and stage it in a fresh review directory before committing. Old pins stay in Git history. If a reference becomes unavailable, verify the publisher's branch, release history, and license evidence before redirecting or retiring it. See the [upstream skills guide](docs/upstream-skills.md).
