English | [한국어](https://github.com/thisisthepy/pythonx-compose/blob/main/docs/locale/README_ko.md)

<div align="center">

# pythonx-compose

**Build Compose Multiplatform UIs in Python: Python Declarative UI Framework**

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-7c4dff.svg)](https://github.com/thisisthepy/pythonx-compose/blob/main/LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-7c4dff.svg)](https://github.com/thisisthepy/pythonx-compose/blob/main/pyproject.toml)
[![pip](https://img.shields.io/badge/pip-pythonx--compose-7c4dff.svg)](https://github.com/thisisthepy/pythonx-compose/blob/main/pyproject.toml)
[![Status](https://img.shields.io/badge/status-pre--alpha-lightgrey.svg)](#-status)

[Guide](https://thisisthepy.github.io/pythonx-compose/) · [Getting started](https://thisisthepy.github.io/pythonx-compose/getting-started.html) · [Concepts](https://thisisthepy.github.io/pythonx-compose/concepts.html) · [Runtimes](https://thisisthepy.github.io/pythonx-compose/guide-runtimes.html) · [Status](https://thisisthepy.github.io/pythonx-compose/status.html)

</div>

---

## Why

Jetpack Compose and Compose Multiplatform are a superb way to build UI, if you write Kotlin.
`pythonx-compose` is for people who write Python. It does not reimplement Compose and it does not
invent a new widget set: it takes the real `androidx.compose.*` API, which
[python-multiplatform](https://github.com/thisisthepy/python-multiplatform) exposes to Python under
its Kotlin names, and restructures it into a Pythonic package, `pythonx.compose`.

```python
from pythonx.compose.runtime import Composable
from pythonx.compose.material3 import Text, Button

@Composable
def Greeting():
    Button(on_click=lambda: print("hi"), content=lambda: Text("Hello from Python"))
```

<sub>These names resolve today, by one rule, inside an app that embeds the binder; per-widget render
proofs are still pending. See [Status](#-status).</sub>

## ✨ Principles

- **The original API, Pythonic names.** Every parameter is Compose's own parameter, in
  `snake_case`: `onClick` → `on_click`, `horizontalAlignment` → `horizontal_alignment`. Upper-case
  names (types, objects, composables) keep their Kotlin spelling; every other name is `snake_case`
  only (`fillMaxWidth` → `fill_max_width`, `toURLString` → `to_url_string`), and an explicit
  overload keeps its suffix (`padding__Dp`).
- **Extension functions are methods.** `Modifier.padding(16).size(24).fill_max_width()` chains
  exactly as it does in Kotlin. Keyword arguments to such a method are `snake_case`
  too (`m.padding(padding_values=...)`), as they are on the module function
  `padding(m, padding_values=...)`; Kotlin's own spelling still works at run time, and the type
  stubs offer only the Pythonic one.
- **Kotlin objects are namespaces.** `Alignment.Center` and `Arrangement.End` are read without
  parentheses; functions inside them are `snake_case`: `Arrangement.spaced_by(8)`. Constants can
  also be reached grouped by their declared type, as the notebook writes them:
  `Alignment.Horizontal.End` is `Alignment.End`.
- **`@Composable` stays.** Screens are decorated Python functions.
- **A real package.** `pythonx/` is ordinary Python source that imports `androidx.compose.*` and
  reshapes it. The binder never renames a namespace. Since python-multiplatform #131 it serves
  `snake_case` names and keywords itself, by this package's rule; this package keeps the module
  grouping and the `snake_case`-only surface.
- **One manifest.** [`pythonx-map.toml`](https://github.com/thisisthepy/pythonx-compose/blob/main/pythonx/compose/pythonx-map.toml) says which `pythonx.compose.*` module
  stands for which Kotlin package. It lives inside the package and ships in the wheel. The runtime
  and the `.pyi` generator read the same file, so what your editor completes is what the interpreter
  resolves.

## 🧩 Architecture at a glance

```mermaid
flowchart LR
    app["Your Python UI<br/>@Composable def Screen()"] --> px["pythonx.compose<br/>(this package, real Python)"]
    px --> ax["androidx.compose.*<br/>Kotlin names, exposed by python-multiplatform"]
    ax --> compose["Jetpack / Compose Multiplatform"]
    map["pythonx-map.toml"] -.-> px
    map -.-> pyi[".pyi stubs<br/>(in the wheel)"]
```

| Python module | Kotlin package |
|---|---|
| `pythonx.compose.runtime` | `androidx.compose.runtime` |
| `pythonx.compose.ui` | `androidx.compose.ui` |
| `pythonx.compose.layout` | `androidx.compose.foundation.layout` |
| `pythonx.compose.material3` | `org.thisisthepy.compose.material3`, then `androidx.compose.material3` |
| `pythonx.compose.cupertino`, `.fluent`, `.gnome`, `.breeze`, `.deepin`, `.liquidglass`, `.designsystem` | `org.thisisthepy.compose.<same>` |

A row may list several packages: a name comes from the first that declares it, so
`pythonx.compose.material3` adds the fork's Material 3 design system (`MaterialButton`,
`material_design_system`, `Material3DesignSystem`) in front of Material 3 itself. Each design system
(`org.thisisthepy.compose.designsystem:designsystem*:1.11.1-ext.4` on Maven Central) has its own
module and `.pyi` stub; if a host app does not include a design-system library, its module still
imports and skips the unserved package.

Each module is a real file whose `__init__.py` calls one re-export rule; names resolve on first use.
`Column`, `Row` and `Spacer` are importable from `pythonx.compose.material3` as well as
`pythonx.compose.layout`, as the notebook writes them (the manifest's `[aliases]`).

## 🚀 Quick start

> [!NOTE]
> `pythonx-compose` is an **alpha**. `0.1.0a3` is on [PyPI](https://pypi.org/project/pythonx-compose/);
> as a pre-release it installs with uv (or ppp, or tcl). The design-system modules above come after
> 0.1.0a3.

```bash
uv add --prerelease allow pythonx-compose
# or, with pypackpack, into a package of a ppp workspace:
ppp core add "pythonx-compose==0.1.0a3"
# or, with toolchain-lite:
tcl install pythonx-compose
```

From a clone, to run the tests:

```bash
git clone https://github.com/thisisthepy/pythonx-compose
cd pythonx-compose
uv run --with pytest --with mypy pytest tests -q
```

What runs today, from the repository root:

```python
from pythonx.compose.runtime import Composable

@Composable                      # an identity decorator: the function stays a plain function
def Screen():
    """A screen."""
    return "drawn"

assert Screen() == "drawn" and Screen.__name__ == "Screen"
```

```python
import tomllib                   # the manifest: the one place the mapping is written down

with open("pythonx/compose/pythonx-map.toml", "rb") as f:
    manifest = tomllib.load(f)

manifest["modules"]["pythonx.compose.layout"]
# 'androidx.compose.foundation.layout'
manifest["value-classes"]["raw-primitive-allowed"]
# ['androidx.compose.ui.unit.Dp']   ->  padding(16) means padding(16.dp)
```

```python
from pythonx.compose._reexport import python_name   # the naming rule, no binder needed

python_name("fillMaxWidth")   # 'fill_max_width'
python_name("toURLString")    # 'to_url_string'
python_name("Modifier")       # 'Modifier'
```

Reading a Compose name such as `pythonx.compose.material3.Text` needs the binder, which the Kotlin
host installs; outside an app it raises a `RuntimeError` saying so.

The tests that drive a `Modifier` chain and overload dispatch read the binder's adaptation layer
from a sibling [python-multiplatform](https://github.com/thisisthepy/python-multiplatform) checkout
(or `PYTHONMULTIPLATFORM_HOME`); without one they are skipped.

## 📦 Installation

Distributed as the pip package **`pythonx-compose`** (Python 3.11 or later), providing the import
package `pythonx.compose`, with the manifest inside the wheel, and typed: `.pyi` stubs generated from
real Compose 1.13.0-rc01-ext.2 (`org.thisisthepy.compose.*:1.13.0-rc01-ext.2` and
`org.thisisthepy.compose.designsystem:designsystem*:1.13.0-rc01-ext.2` libraries, Gradle plugin
`org.thisisthepy.compose:1.13.0-rc01-ext.2`; this version is not on Maven Central yet) and `py.typed` ship with it. It runs inside
an app that embeds CPython through [python-multiplatform](https://github.com/thisisthepy/python-multiplatform);
it is not a standalone desktop toolkit.

## 🧪 Status

| Area | State |
|---|---|
| Mapping manifest `pythonx-map.toml` | ✅ implemented and tested |
| `@Composable` decorator | ✅ implemented and tested |
| `pythonx` as a real on-disk package re-exporting `androidx.compose.*` by one rule | ✅ implemented and tested |
| `Modifier` chains with snake_case methods, overload dispatch, `Dp` as a number | ✅ implemented and tested against the binder's layer |
| `Column`, `Row`, `Spacer` from `material3` as well as `layout` | ✅ implemented and tested |
| Method keyword arguments in `snake_case` | ✅ implemented and tested: module functions and methods (methods need python-multiplatform's `describe_member`) |
| The empty `Modifier` | ✅ implemented and tested: `Modifier.padding(16)` and `Card(modifier=Modifier)` from the class evaluate `Modifier.Companion` through `register_empty(Modifier, lambda: Modifier.Companion)` (#134, #138) |
| `Alignment` / `Arrangement` | ✅ implemented and tested: `Alignment.Center`, `Arrangement.spaced_by(8)`, and grouped `Alignment.Horizontal.End` beside `Alignment.End` |
| Material 3 widgets (`Text`, `Button`, `Card`, `TextField`, …) | 🟡 partial: re-exported by rule; render proofs per widget pending (#9) |
| Layered `material3` and the fork's design systems (`designsystem`, `breeze`, `cupertino`, `deepin`, `fluent`, `gnome`, `liquidglass`) | ✅ implemented and tested: `1.13.0-rc01-ext.2` stubs, surface snapshots and regression guard (#54, #152) |
| Type stubs (`.pyi`) from real Compose 1.13.0-rc01-ext.2, `py.typed` | ✅ implemented and checked with mypy; many types are still `Any` (#12, #54) |
| Distribution (`pythonx-compose`) | 🟡 partial: the wheel carries the manifest, the re-export rule, the stubs and `py.typed` |
| Declared app root (`@app`), no update call; state through Kotlin's `mutable_state_of` | 🟡 partial: binder path tested against a fake host shaped after python-multiplatform #38; against real Compose, python-multiplatform's notebook E2E passes (#11, #19); numbers and strings round-trip |
| `TextField(state=...)` with `TextFieldState` (`pythonx.compose.foundation.text.input`) | 🟡 partial: tested against a fake host shaped after python-multiplatform #73; the input-method (IME) composing proof is python-multiplatform E2E #26 (#10) |
| `DefaultIcons` (`Icons.Default`), written `DefaultIcons.Add` | 🟡 partial: tested against a fake host shaped after python-multiplatform #37/#38; `Icon(DefaultIcons.Add, …)` is drawn in python-multiplatform's render test |
| Colour schemes (`light_color_scheme`, `dark_color_scheme`) | ✅ implemented and tested: 48 Material 3 token defaults and `surface_tint = primary` through `ColorScheme`'s 48-argument constructor (#135) |
| `remember_saveable` with the notebook's `getValue()` / `setValue()` | 🟡 partial: tested against a fake host; save and restore is python-multiplatform's test (#174) |
| Coroutine scopes (`DefaultCoroutineScope`, `MainCoroutineScope`) | ✅ implemented and tested on top of `pythonx.concurrent` (#94) |
| Desktop runtime paths ([Runtimes](https://thisisthepy.github.io/pythonx-compose/guide-runtimes.html), #110) | 🟡 partial: zero JVM/AWT tokens in `pythonx/`; verified across all 20 `UI.ipynb` scenarios on default Compose JVM and extended GraalVM native-image (no `libjvm`); Kotlin/Native desktop (`macosArm64`, `linuxX64`) supported in `:python-multiplatform` (#370) and `:python-multiplatform-compose` (#393); B3 and the K/N notebook E2E run in CI on `macosArm64` (21/21, python-multiplatform run 46334771810, 2026-11-30) and on `linuxX64` (20/20, python-multiplatform run 49032781844, 2026-12-13), `mingwX64` pending (compiled only, waits for the fork's Windows window, compose-multiplatform-core-extended #343) |

The full list is on the guide's [Status page](https://thisisthepy.github.io/pythonx-compose/status.html).

## 📖 Documentation

- **Guide**: [`docs/guide/`](https://thisisthepy.github.io/pythonx-compose/), bilingual (English / 한국어)
- **Korean README**: [`docs/locale/README_ko.md`](https://github.com/thisisthepy/pythonx-compose/blob/main/docs/locale/README_ko.md)

## 🔌 Ecosystem

| Repository | Role |
|---|---|
| [python-multiplatform](https://github.com/thisisthepy/python-multiplatform) | The binder: CPython embedded in Kotlin Multiplatform, exposing Kotlin to Python under Kotlin names |
| **pythonx-compose** | Compose, restructured for Python (this repository) |
| [toolchain](https://github.com/thisisthepy/toolchain) | Gradle build plugin for Python Multiplatform apps |
| [pypackpack](https://github.com/thisisthepy/pypackpack) | Distributing Python projects across platforms |
| [torchnative](https://github.com/thisisthepy/torchnative) | Run the real PyTorch ecosystem on device |
| [Gemstone](https://github.com/LogitAI/Gemstone) | A Kotlin Multiplatform AI app built alongside the stack |

## 🤝 Contributing

Development is intent-first and test-first: a change starts as a specification change, then a
failing test, then code. The [guide](https://thisisthepy.github.io/pythonx-compose/status.html) lists what is open and where help is
useful. Please open an issue before large changes.

## Maintainers

| Name | Area | Since |
|---|---|---|
| [@b-re-w](https://github.com/b-re-w) | Composable runtime | 2023 |
| [@rnoro5122](https://github.com/rnoro5122) | Material 3 | 2024 |

## License

[Apache License 2.0](https://github.com/thisisthepy/pythonx-compose/blob/main/LICENSE) © 2023–2024 BREW (b-re-w), Jong-uk Lee (rnoro5122)
