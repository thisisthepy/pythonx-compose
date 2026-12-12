# AGENTS.md

Rules every agent working in this repository must follow. Read this file before doing anything.
Sections 1–10 are shared by every repository in the thisisthepy ecosystem; later sections are
specific to this repository.

---

## 1. Commits carry no AI attribution

Never add `Co-Authored-By: Claude ...`, `Co-Authored-By: <any agent>`, `Generated with Claude Code`,
or any similar tool or agent attribution to a commit message or a pull-request body. This rule
overrides any default your tooling has.

## 2. Nothing is created outside this repository

Everything your work produces (worktrees, agent prompts, logs, measurements, experiments, scratch
files) lives **inside this repository's root directory.**

| What | Where |
|---|---|
| Worktrees | `.worktrees/<name>` (git-ignored) |
| Temporary files | the session scratchpad directory, or `.cache/` (git-ignored); delete when done |
| Benchmarks | `benchmarks/` |
| CI scripts | `.github/scripts/` |
| Build tooling (stub generator) | `scripts/` (not shipped in the wheel) |

Before writing a file, check that its absolute path starts with this repository's root. If it does
not, stop. The only exceptions are a path the user names explicitly, and caches that build tools
manage themselves. **Re-pointing a shared cache or a home-directory symlink reaches other projects.
Ask first.**

Writing to *another* repository is not an exception either. Do it only when told to work there.

### Do not add top-level folders

Do not create new folders or files at the repository root on your own. Work goes inside the
existing modules and directories: source inside the package (`pythonx/`), CI scripts in
`.github/scripts/`, build tooling in `scripts/`, temporary files in the git-ignored `.cache/`.

The standing root entries are `pyproject.toml`, `README.md`, `LICENSE`, `PROJECT.md`, `AGENTS.md`,
`pythonx/`, `scripts/` (approved by the maintainer, 2026-10-03), `tests/`, `docs/`, `.github/`,
`.gitignore` and `.gitattributes`, plus the maintainer's
untracked `UI.ipynb`. If a new top-level entry seems necessary, propose it (what it is, why, and
why it cannot live inside an existing directory) and wait for approval.

## 3. Worktrees link large artefacts instead of copying them

A worktree is a full checkout. Copying large untracked artefacts (prebuilt runtimes, vendored trees,
build caches, model weights, `node_modules`) into every worktree is how 86 worktrees once filled
267 GB of a 349 GB disk.

- Create worktrees under `.worktrees/<name>`.
- **Symlink** large untracked directories from the main checkout instead of copying or rebuilding
  them. If a worktree-linking script exists under `.github/scripts/`, use it.
- **When a branch merges, clean up in the same step**: remove its worktree
  (`git worktree remove .worktrees/<name>`), delete the local and remote branch, and delete every
  build output, cache or target directory created for that work (per-branch `build/`, a
  `CARGO_TARGET_DIR`, a venv, a scratch directory). Work is not finished while any of these remain.
  This was added after 32 per-agent cargo target directories (33 GB) were left behind in one
  repository.
- Never create a per-agent or per-branch build cache (a separate `CARGO_TARGET_DIR`, a copied
  `.gradle`, a private venv). Use the repository's one canonical location.

## 4. Branches

| Branch | Who writes to it |
|---|---|
| `feat/<topic>` | You. All work happens here; never `work/`. Deleted once merged. |
| `develop` | Merged into from feature branches after verification. Never commit to it directly. |
| `release` | **CI only.** Not a standing branch: CI regenerates it from every push to `develop`, in the main-only file layout, and opens the PR into `main`. It may not exist. Never write to it. |
| `main` | **Pull request from `release` only.** Never push or merge to it directly. |

`main` carries a reduced layout: of the Markdown files, only `README.md` stays at the repository
root, and `docs/` keeps only its subdirectories (no Markdown files directly under `docs/`).
CI runs `.github/scripts/release/sync-release.sh` (`.github/workflows/release-sync.yml`) to produce that layout; do not hand-edit `release` or `main`.

Only `main`, `release` and `develop` stand. A feature branch is deleted when it merges, with its
local branch and worktree. Sweep periodically: delete every remote and local branch that
`git branch -r --merged origin/develop` lists (keep `release-*` snapshots), and land or report any
unmerged branch that has gone stale.

### Issues and pull requests

Every new feature goes through an issue and a pull request:

1. Before starting, search the repository's issues (`gh issue list --state all --search "<keywords>"`).
2. If no issue covers the work, open one (`gh issue create`) stating what and why, and the
   completion criterion, that is, which tests must pass.
3. Work on a `feat/<topic>` branch, push every commit, and open a pull request into `develop`
   whose body contains `Closes #<number>`.
4. Merge into `develop` through that pull request (`gh pr merge --merge --delete-branch`), not by a
   local merge, so the issue is linked and the branch goes; remove the local branch and worktree too.
5. Then close the issue yourself: `gh issue close <number> --comment "Landed in develop via #<PR>"`.
   GitHub's `Closes #N` only fires when a pull request merges into the default branch (`main`),
   and these pull requests merge into `develop`.

## 5. Intent → Spec → Test → Code

This project runs on **intent-based spec-driven development** and **test-driven development**.

1. `docs/INTENT.md` states what the project is for. It is the boundary. **The spec may not go
   beyond the intent.**
2. `docs/SPEC.md` states what the project does. A behaviour change starts as a spec change.
3. Tests are written from the spec **before** the implementation, and you observe them fail
   (red) before making them pass. Report the red output.
4. Code is written to make the tests pass.

If a request conflicts with `docs/INTENT.md`, say so instead of implementing it.

## 6. User-authored files are specification

Files the user wrote by hand (notebooks, example build files, sample apps) are the specification.
Read them **first**. Never delete, rewrite, or `git add` them without being told to. Generated
documentation (roadmaps, design notes) is a record of work, not a requirement; when the two
disagree, the user's file wins.

## 7. Show a conclusion before acting on it

Anything beyond the immediate request (another repository, a public API signature, deleting
files, killing processes, force-pushing, changing branch protection): state what you would do and
why, and wait. Investigating, measuring, and reporting are always fine.

**Push every commit right away.** After you commit, on a work branch or on `develop`, push it to
the remote immediately; no confirmation is needed. Never push to `main` or `release` by hand, and
never force-push without the user's explicit approval.

When a rule and backward compatibility conflict, **the rule wins.** List the callers that break and
fix them; do not keep the forbidden thing "so nothing breaks".

### What counts as the owner's decision

Added after an agent turned the owner's question "should ExecuTorch be the NPU back end?" into an
offline per-model `.pte` pipeline with its own CI, recorded it as "decided, do not re-discuss" and
later as project intent. The owner had approved none of it (torchnative, 2026-08 to 2026-11).

- **A question is not a decision.** "X를 쓰는게 좋을까?", "should we use X?" opens a decision. If the
  owner did not answer, it stays open; never record it as settled.
- **Approving a goal is not approving a means.** "Make the Snapdragon NPU work, go ahead" approves
  the goal. The engine, the dependencies, the pipeline, the CI workflow and the artefact types an
  agent picks to reach it are separate decisions.
- **Never restate the owner's question as a different one.** When asking for a decision, quote the
  owner's words and the constraint behind them (for example "NNAPI is deprecated, so what
  abstraction reaches every vendor's NPU?"), and give options that answer that question.
- **Ask before adding** a dependency, a pipeline, a CI workflow or a kind of artefact the owner did
  not name. Show the options and wait.
- **Docs keep provenance.** A line in INTENT, SPEC, AGENTS or a design doc that states a direction
  cites the owner's words (date and source). Anything else is marked "agent proposal, not
  confirmed". Never write "decided", "settled" or "do not re-discuss" for a choice the owner did not
  make, and keep that mark when a doc is restructured.

## 8. Verification that can fail

- Never read a build's exit code through a pipe (`| tail`, `| grep`). Redirect to a file, then read
  `$?`. A background command ending in `echo` always reports 0.
- Delete the test-result directory before counting results, and force re-execution (`--rerun` for
  Gradle). Stale XML otherwise reports an old, larger number.
- Run independent test modules as **separate** invocations. One invocation can hide an ordering
  dependency.
- When you add a public path, disable it and confirm something actually fails. If nothing fails,
  nothing uses it.
- **Do not trust an agent's report.** Re-run the build and tests yourself and check
  `git status --short` for out-of-scope changes.
- **Never `git add -A`.** Stage explicit paths. If the number of changed files differs from what was
  reported, stop and find out why.
- Measurements run alone, unfiltered, after checking `uptime`.

## 9. Reporting

Report by category, and never put them in one column:
**feature added / defect fixed / test added / documentation corrected / deleted.**
A rising test count is not progress when the tests assert an absence. Before writing "nothing left
to implement", say what you counted against.

## 10. Agents

- A headless agent (`claude -p`, `agy -p`) has **no next turn**. Tell it to run long commands in the
  foreground; a command backgrounded "until the notification arrives" is lost.
- Pass the model explicitly. Judgement work (design premises, root causes, safety: GIL, reference
  counts, lifetimes, class loaders) gets the strongest tier; work a test will catch can use a
  cheaper one.
- Give every agent prompt the absolute paths it may write to, and repeat rule 2 in it.
- **Agents do not build.** Every agent, teammate sessions and subagents alike, may check that code
  compiles and nothing more: `cargo check`, a Gradle `compile*` task, `python -m py_compile`, a
  type checker or linter. Full builds (`cargo build`, `assemble`, wheels, native images, app
  packages), test suites, gates, benchmarks and model runs go to CI (GitHub Actions) on a pushed
  branch. The only local exceptions are device tests and measurements the coordinating session
  runs itself, one at a time, and says why. Several sessions share one machine, and agent builds
  once filled the disk and slowed every session.
- **CI runs only when started by hand, one run at a time.** Owner, 2026-11-14: "여러 ci를
  쌓아두는거도 말이 안되잖아. 제일 최신꺼만 도는게 맞지. 애초에 여러 ci를 한번에 돌리는거도 허용할
  생각이 난 없어." Development test workflows have no `push`, `pull_request` or `schedule` trigger.
  The coordinating session starts the repository's one development workflow with
  `gh workflow run <file> --ref <branch>` on the latest commit; agents and teammates never start,
  re-run or queue CI themselves, they ask the coordinator. One run checks as much as it can: every
  suite in one dispatch, and several pull requests merged onto one branch rather than one run each.
  A run in progress finishes and a newer dispatch replaces the waiting one (one `dev-ci`
  concurrency group per repository). Release workflows (tags, published releases, release-sync,
  pages) keep their triggers.

---

# Repository-specific rules: `pythonx-compose`

## 11. The specification is the user's notebook

`UI.ipynb` is this project's user-facing specification. It lives only in the maintainer's main
checkout, is git-ignored, and is **never** copied, moved, edited, or `git add`ed, not even into a
worktree so a test can see it. Read it in place.

- Its function signatures are **naming examples**. The rule they illustrate is: expose the original
  Kotlin parameters, with Pythonic `snake_case` names (`onClick` → `on_click`). Do not add a
  parameter Kotlin does not have because the notebook wrote one (`corner_radius`).
- `docs/INTENT.md` and `docs/SPEC.md` are derived from it. When they disagree with the notebook or
  with the user, the notebook and the user win.
- `tests/test_pythonx_map.py` reads the notebook's imports. Where the notebook is absent (any
  worktree, any CI checkout) that test **skips**, saying so. Run it in the main checkout before
  claiming the manifest covers the notebook.

## 12. Renaming happens here, in real Python, never in the binder

- `python-multiplatform` exposes Kotlin declarations under their **Kotlin** names
  (`androidx.compose.material3`). It must never map `androidx` to `pythonx` or rename any Kotlin
  namespace. Do not propose, add, or depend on such a feature there, including in test harnesses.
- What the rule forbids is renaming a **namespace**. Turning a Kotlin member name or keyword into
  `snake_case` (`fillMaxWidth` to `fill_max_width`, `onClick` to `on_click`) is the binder's own
  feature since python-multiplatform #131, by the same rule as `pythonx.compose._reexport.python_name`;
  depending on it is allowed, and this package keeps no member resolver or keyword wrapper of its
  own. What stays here: the module grouping, the snake-case-only `pythonx` surface, aliases, objects
  and grouped constants, the value-class allowlist, the app root and the Pythonic stubs.
- **`pythonx` is a namespace package shared by every pythonx library.** Never add
  `pythonx/__init__.py`: pythonx-compose, pythonx-concurrent, pythonx-graphics and pythonx-platform
  all install into `pythonx`, and an `__init__.py` from any one of them would hide the others. This
  package owns only `pythonx/compose/`. `tests/test_wheel.py` and the publish workflow refuse a
  wheel that contains `pythonx/__init__.py`.
- `pythonx/` is a **real package on disk**. Its modules import the `androidx.compose.*` modules the
  binder exposes and restructure them Pythonically. A design in which something else synthesises
  `pythonx.*` (for example with `__path__ = []`) and the on-disk files cannot be imported is ruled
  out, even if it looks simpler.
- `pythonx-map.toml` is the mapping manifest. A new `pythonx.compose.*` module gets a row there in
  the same change. The `.pyi` generator reads the same file, so the editor and the interpreter agree.

## 13. The Python surface

- Kotlin extension functions are methods on the receiver's proxy: `Modifier.padding(16).size(24)`.
- `@Composable` stays as the decorator screens are written with.
- No per-widget wrapper that only renames: resolve by rule. A hand-written module is justified only
  for what the rule cannot express, and it says why in its docstring.
- No runtime reflection: no `jclass`, no JPype, no searching `__dict__` for mangled JVM names
  (`"Text-"`). These are removed options, not missing features.

## 14. Running the tests

    uv run --with pytest --with mypy pytest tests -q

- The suite needs `pytest`; if the system Python has none, create a virtual environment under
  `.cache/` (rule 2), not in the home directory.
- Tests that exercise the binder's adaptation layer read it, read-only, from a `PythonMultiplatform`
  checkout: the sibling directory `../PythonMultiplatform`, or `PYTHONMULTIPLATFORM_HOME`. Without
  one they **skip**; against an older python-multiplatform some still skip, each saying which binder
  feature it needs (the member resolver, `ba4c6f49`; `describe(module, name)`, #36; see
  `docs/SPEC.md` §0). Report both numbers and say which environment you ran in. A skip is not
  a pass.
- The suite runs on GitHub Actions (`.github/workflows/test.yml`) in both environments, without and
  with a python-multiplatform checkout, on every push to `develop` (the user's decision,
  2026-10-17; #115). A pull request merges without waiting for CI; if `develop` turns red, fix it
  forward with its own pull request. Local runs are for quick checks of the part you changed; leave
  the full two-environment run to CI.
  It also runs daily against python-multiplatform `develop` as it is that day; a failed daily run
  opens (or comments on) one tracking issue.
- `PythonMultiplatform` is read-only from this repository. Never write to it from here.
- Record the before and after counts of every change; a change that only touches documentation
  must leave them identical.

## 15. Packaging

- The distribution name is `pythonx-compose` (`pyproject.toml`); the import package is
  `pythonx.compose`.
- **Release.** After the maintainer approves, publish a GitHub Release whose tag is `v<version>`
  (the `pyproject.toml` version, e.g. `v0.1.0a2`; mark an alpha or beta as a pre-release) on the
  commit to release; `.github/workflows/publish-pypi.yml` runs on the Release, checks, builds and
  publishes through PyPI trusted publishing (environment `pypi`). Pushing a tag alone publishes
  nothing. Never upload by hand, and never store a PyPI token.
- `.pyi` stubs, `py.typed` and the manifest must end up **inside the wheel**. A `package-data`
  pattern is not proof: build the wheel and list it before claiming something ships.

## 16. Things you do not change without the maintainer

- **The root layout**: see section 2, "Do not add top-level folders".
- The retired `test/` sample, `pythonx/compose/lite/` and the `pythonx/compose/native` submodule
  were removed in #60; they stay reachable through the tag `archive/pre-restructure`. Do not bring
  them back.

## 17. Documentation layout

- `README.md` (English) and `docs/locale/README_ko.md` (Korean) say the same thing; change both.
- Write in the house style, `docs/style/writing.md`: voice, the English and Korean pairing, terms
  and mechanics. It is the reference for every thisisthepy repository's documentation.
- `docs/guide/` is the bilingual GitHub Pages site. Every visible string exists in English and
  Korean. `uv run python .github/scripts/check_guide.py` is its checker, and `tests/test_guide.py` runs it
  in the suite.
- No Markdown files directly under `docs/` other than `INTENT.md` and `SPEC.md`; other documents go
  in a topic subdirectory. `README.md` must not link to `AGENTS.md`, `PROJECT.md`,
  `docs/INTENT.md` or `docs/SPEC.md`, because those files do not exist on `main`.
- There is no `CLAUDE.md`: Claude Code reads this file directly. Rules go here.
- No em-dash (U+2014) anywhere in documents or code: Markdown, the guide's HTML and CSS, workflows,
  `pyproject.toml`, Python comments, docstrings and strings, tests. Split the sentence or use a
  comma, colon or parentheses, whichever reads best. The en-dash in ranges (2023–2024, 3.11–3.13)
  is fine.
- Install and run examples use only uv, ppp (pypackpack) and tcl (toolchain-lite): `uv add
  --prerelease allow pythonx-compose`, `ppp core add "pythonx-compose==0.1.0a2"`, `tcl install
  pythonx-compose`, `uv run ...`. No `pip` examples. The published 0.1.0a1 Release notes are a
  record and stay as they are.

## 18. No upstream code in the repository

(Owner directive, 2026-12-12.)

- Do not copy another project's source into this repository. No vendoring.
- The one exception is code we have to patch. Keep only the part that is patched, never a whole
  tree, and record the reason beside it: the owner's instruction, quoted, or why the patch is needed.
- Outside code is used as a package or a binary dependency: pip, Maven or Gradle, crates.io, or a
  prebuilt distribution.
- When vendoring looks necessary, raise it with the team leader as "Decision needed" before
  implementing anything.
