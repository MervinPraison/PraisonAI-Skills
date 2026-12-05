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
