# Official PixiJS Agent Skills provenance

Kestrel imports the two skills and their references from the official
PixiJS Agent Skills repository. [Upstream repository](https://github.com/pixijs/pixijs-skills)

- Pin `93784384269b1d8677fb2ae166c81d750cba4281`. [Upstream revision](https://github.com/pixijs/pixijs-skills/commit/93784384269b1d8677fb2ae166c81d750cba4281)
- The PixiJS v8 reference uses source from v8.23.0. [Core sync](https://github.com/pixijs/pixijs-skills/commit/a51a3f087133022bcad051793dadff757b2a14c1)
- The PixiJS 3D reference uses `@pixi/3d` source at `8dab2a21d119211cf30622fb9fedb55c2b2c6a16`. [3D sync](https://github.com/pixijs/pixijs-skills/commit/14eb963e5c576420ef279fd32d9fcd2e9390a5be)
- The import contains all **83 Markdown files** at their upstream paths under `skills/`. The test suite checks each file's Git blob SHA-1 and byte count. [File manifest](manifest.json)
- The MIT license and original PixiJS copyright notice accompany the import. Retain both when redistributing the files. [License](LICENSE)

Upstream moved the 25 specialist skills into the core skill's
topic references and added a 3D entry. The original import record
identifies the earlier v8.22.0 snapshot.
[Original import](../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-05-pixijs-skills-import-r01.md)

## Scope and trust

Use the core entry for PixiJS v8 tasks and the 3D entry for `@pixi/3d`
tasks. Follow links to the topic files that apply to the task.
[Skill catalog](../../skills/INDEX.md#pixijs-v8--official-upstream-skill-package)

Apply Kestrel's operating contract and permission checks when using
upstream examples. Check the project package versions before relying on
an API signature. [Core API index](https://pixijs.download/release/docs/llms.txt) · [3D API index](https://3d.pixijs.download/release/docs/llms.txt)

## Updating the upstream snapshot

1. Review upstream license, changed files, API/release compatibility, and external links at a **new explicit source commit**.
2. Copy the upstream `skills/` tree from that commit. Update the pin, file manifest, and retained license. Retire paths that upstream removed.
3. Check catalog entries, reference links, and vendored blob hashes. Run the repository validation and test suite. [Validation commands](../../README.md#validate)
4. Review the diff and run a focused trial of the relevant PixiJS operations at the package versions recorded for the trial.
5. Submit the result for Kestrel PR review.
