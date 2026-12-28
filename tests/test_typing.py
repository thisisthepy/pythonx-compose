"""A type checker reads the committed stubs the way the interpreter resolves names.

Each case is a small program type-checked by mypy against this checkout's `pythonx.compose` stubs
(`MYPYPATH` is the repository root). Correct code must pass; a misspelled keyword or function must
fail, naming what is wrong, because a stub that accepts everything proves nothing.

Needs `mypy` importable in the running interpreter; without it the tests skip, and a skip is not a
pass.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRATCH = REPO / ".cache"


def _mypy(program: str) -> tuple[int, str]:
    """mypy's exit code and output for one program, with this checkout's stubs on the path."""
    SCRATCH.mkdir(exist_ok=True)
    SCRATCH.mkdir(exist_ok=True)  # git-ignored, so absent on a fresh checkout such as CI's
    with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
        source = Path(scratch) / "program.py"
        source.write_text(textwrap.dedent(program), encoding="utf-8")
        env = {**os.environ, "MYPYPATH": str(REPO)}
        done = subprocess.run(
            [sys.executable, "-m", "mypy", "--no-error-summary", "--show-error-codes",
             "--cache-dir", str(Path(scratch) / "cache"), "--python-version", "3.11", str(source)],
            cwd=REPO, env=env, capture_output=True, text=True,
        )
        return done.returncode, done.stdout + done.stderr


class TheStubsTypeCheck(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if importlib.util.find_spec("mypy") is None:
            raise unittest.SkipTest("mypy is not installed; the stubs cannot be type-checked here")

    def assertPasses(self, program: str) -> None:
        code, output = _mypy(program)
        self.assertEqual(0, code, output)
        self.assertEqual("", output.strip())

    def assertFails(self, program: str, *expected: str) -> None:
        code, output = _mypy(program)
        self.assertEqual(1, code, output)
        for fragment in expected:
            self.assertIn(fragment, output)

    def test_the_notebook_imports_and_a_modifier_chain_pass(self):
        self.assertPasses("""
            from pythonx.compose.layout import Column, Arrangement
            from pythonx.compose.ui import Modifier, Alignment
            from pythonx.compose.material3 import Text, Column as M3Column, Row, Spacer
            from pythonx.compose.runtime import Composable

            def chain(m: Modifier) -> Modifier:
                return m.padding(16).fill_max_width()

            @Composable
            def Screen() -> None:
                Column(
                    vertical_arrangement=Arrangement.SpaceBetween,
                    horizontal_alignment=Alignment.CenterHorizontally,
                    content=lambda scope: Text("hi", font_size=20),
                )
                M3Column(content=lambda scope: None)
        """)

    def test_every_committed_stub_type_checks(self):
        """mypy reports errors inside a stub it reads from the search path, so this checks them all."""
        import tomllib

        with (REPO / "pythonx" / "compose" / "pythonx-map.toml").open("rb") as handle:
            modules = sorted(tomllib.load(handle)["modules"])
        self.assertPasses("".join(f"import {module}\n" for module in modules))

    def test_a_methods_keywords_are_snake_case_in_the_stubs(self):
        """SPEC S4.1: the stubs are Pythonic-only; the runtime also accepts Kotlin's spelling."""
        self.assertPasses("""
            from pythonx.compose.ui import Modifier

            Modifier.padding(padding_values=None)
        """)
        self.assertFails("""
            from pythonx.compose.ui import Modifier

            Modifier.padding(paddingValues=None)
        """, '"paddingValues"', 'did you mean "padding_values"')

    def test_a_defaults_objects_members_type_check(self):
        """Issue #148: the `*Defaults` objects carry their members (`ButtonDefaults.buttonColors()`)."""
        self.assertPasses("""
            from pythonx.compose.material3 import ButtonColors, ButtonDefaults, CardColors, CardDefaults

            b: ButtonColors = ButtonDefaults.button_colors()
            c: CardColors = CardDefaults.card_colors()
        """)

    def test_a_modifier_chain_on_the_class_passes(self):
        self.assertPasses("""
            from pythonx.compose.ui import Modifier

            m: Modifier = Modifier.padding(16).fill_max_width()
        """)

    def test_modifier_class_passed_as_an_argument_type_checks(self):
        """Issue #134 (python-multiplatform #308): `Card(modifier=Modifier)` and `Spacer(modifier=Modifier)`."""
        self.assertPasses("""
            from pythonx.compose.material3 import Card, Spacer, Text
            from pythonx.compose.ui import Modifier

            Card(modifier=Modifier, content=lambda scope: Text("hi"))
            Spacer(modifier=Modifier)
        """)
        self.assertFails("""
            from pythonx.compose.material3 import Card
            from pythonx.compose.ui import Alignment

            Card(modifier=Alignment, content=lambda scope: None)
        """, "type[Alignment]", "Modifier | type[Modifier]", "[arg-type]")

    def test_a_misspelled_keyword_fails(self):
        self.assertFails("""
            from pythonx.compose.material3 import Text

            Text("hi", fontSize=20)
        """, '"fontSize"', 'did you mean "font_size"')

    def test_a_misspelled_function_fails(self):
        self.assertFails("""
            from pythonx.compose.ui import Modifier

            Modifier.padding(16).fillMaxWidth()
        """, '"fillMaxWidth"', "[attr-defined]")

    def test_a_grouped_constant_type_checks(self):
        """SPEC S7.1: `Alignment.Horizontal.End` beside `Alignment.End`; `Top` is no `Horizontal`."""
        self.assertPasses("""
            from pythonx.compose.ui import Alignment
            from pythonx.compose.layout import Arrangement

            a = Alignment.Horizontal.End
            b = Alignment.End
            c = Arrangement.HorizontalOrVertical.SpaceBetween
        """)
        self.assertFails("""
            from pythonx.compose.ui import Alignment

            Alignment.Horizontal.Top
        """, '"Top"', "[attr-defined]")

    def test_an_object_function_and_nested_types_type_check(self):
        """SPEC S7.1: `Arrangement.spaced_by` is a static method; a nested type is the group too."""
        self.assertPasses("""
            from pythonx.compose.layout import Arrangement, Column
            from pythonx.compose.ui import Alignment

            a = Arrangement.spaced_by(8)
            Column(vertical_arrangement=a, horizontal_alignment=Alignment.Horizontal.End, content=lambda scope: None)
            Column(horizontal_alignment=Alignment.CenterHorizontally, content=lambda scope: None)
        """)
        self.assertFails("""
            from pythonx.compose.layout import Arrangement

            Arrangement.spacedBy(8)
        """, '"spacedBy"', "[attr-defined]")
        self.assertFails("""
            from pythonx.compose.layout import Column
            from pythonx.compose.ui import Alignment

            Column(horizontal_alignment=Alignment.Vertical.Top, content=lambda scope: None)
        """, "[arg-type]")

    def test_a_property_and_its_setter_type_check(self):
        self.assertPasses("""
            from pythonx.compose.ui import ImageComposeScene

            def flip(scene: ImageComposeScene) -> None:
                scene.layout_direction = scene.layout_direction
        """)

    def test_default_icons_imports_from_material3(self):
        """INTENT 5.7: the alias is `Icons.Default`, which the stub types as `Icons.Filled`;
        `Icons.Filled.Add` is an `ImageVector` (python-multiplatform #68)."""
        self.assertPasses("""
            from pythonx.compose.material3 import DefaultIcons, Icon
            from pythonx.compose.material.icons import Icons

            same: Icons.Filled = DefaultIcons
            Icon(DefaultIcons.Add, content_description=None)
            Icon(Icons.Default.Add, content_description=None)
        """)

    def test_a_default_icon_is_an_image_vector(self):
        """`DefaultIcons.Add` is typed, not `Any`: an `ImageVector` is no `int`."""
        self.assertPasses("""
            from pythonx.compose.material3 import DefaultIcons
            from pythonx.compose.ui.graphics.vector import ImageVector

            v: ImageVector = DefaultIcons.Add
        """)
        self.assertFails("""
            from pythonx.compose.material3 import DefaultIcons

            n: int = DefaultIcons.Add
        """, "[assignment]")

    def test_a_vertical_arrangement_constant_types_a_column_and_a_row(self):
        """python-multiplatform #71: `SpaceBetween` is a `HorizontalOrVertical`, both a
        `Horizontal` and a `Vertical`; `Start` is a `Horizontal` only."""
        self.assertPasses("""
            from pythonx.compose.layout import Arrangement, Column, Row

            Column(vertical_arrangement=Arrangement.SpaceBetween, content=lambda scope: None)
            Row(horizontal_arrangement=Arrangement.SpaceBetween, content=lambda scope: None)
            Row(horizontal_arrangement=Arrangement.Start, content=lambda scope: None)
            h: Arrangement.HorizontalOrVertical = Arrangement.SpaceBetween
        """)
        self.assertFails("""
            from pythonx.compose.layout import Arrangement, Column

            Column(vertical_arrangement=Arrangement.Start, content=lambda scope: None)
        """, "[arg-type]")
        self.assertFails("""
            from pythonx.compose.layout import Arrangement

            n: int = Arrangement.SpaceBetween
        """, "HorizontalOrVertical", "[assignment]")

    def test_an_unknown_default_icon_fails(self):
        self.assertFails("""
            from pythonx.compose.material3 import DefaultIcons

            DefaultIcons.NoSuchIcon
        """, "NoSuchIcon", "[attr-defined]")
        self.assertFails("""
            from pythonx.compose.material3 import DefaultIcons

            DefaultIcons.NotAnIcon
        """, "NotAnIcon", "[attr-defined]")

    def test_remember_saveable_types_the_notebook_spelling(self):
        """Issue #102: `getValue()`, `setValue(...)` and `.value` on what `remember_saveable` returns."""
        self.assertPasses("""
            from pythonx.compose.runtime import SaveableState, remember_saveable

            messages: SaveableState = remember_saveable("")
            backup = messages.getValue()
            messages.setValue("changed")
            messages.value = backup
            current = messages.value
        """)

    def test_what_remember_saveable_holds_is_a_saveable_scalar(self):
        """Issue #118: only an int, float, bool or str is saved, as Kotlin's type rule says."""
        self.assertFails("""
            from pythonx.compose.runtime import remember_saveable

            remember_saveable("").setValue([1])
        """, "[arg-type]")

    def test_composable_keeps_the_screens_signature(self):
        """Issue #118: `@Composable` returns the function it is given, not `Any`."""
        self.assertFails("""
            from pythonx.compose.runtime import Composable

            @Composable
            def Screen() -> None: ...

            Screen(1)
        """, "Too many arguments")

    def test_what_remember_saveable_returns_has_no_other_spelling(self):
        self.assertFails("""
            from pythonx.compose.runtime import remember_saveable

            remember_saveable("").get_value()
        """, "get_value")

    def test_a_member_function_of_a_kotlin_class_is_typed(self):
        """Issue #125: member functions reach the stubs (python-multiplatform #215), so a checker knows
        `TextFieldState.edit(block)` and its argument."""
        self.assertPasses("""
            from pythonx.compose.foundation.text.input import TextFieldState

            TextFieldState("hi").edit(lambda buffer: None)
        """)
        self.assertFails("""
            from pythonx.compose.foundation.text.input import TextFieldState

            TextFieldState("hi").edit()
        """, "[call-arg]")

    def test_a_text_field_state_types_the_state_overload(self):
        """Issue #10: `TextField(state=...)`, the state made by `pythonx.compose.foundation.text.input`."""
        self.assertPasses("""
            from pythonx.compose.foundation.text.input import TextFieldState, remember_text_field_state
            from pythonx.compose.material3 import TextField
            from pythonx.compose.ui import Modifier

            f = TextFieldState("hi")
            s: str = f.text
            f.set_text_and_place_cursor_at_end("x")
            f.clear_text()
            g: TextFieldState = remember_text_field_state("")
            TextField(state=f)
            TextField(state=f, modifier=Modifier.padding(8))
        """)

    def test_a_text_field_without_a_kotlin_counterpart_fails(self):
        """The notebook's `text_state=` and `padding=` are written `state=` and `modifier=`."""
        self.assertFails("""
            from pythonx.compose.foundation.text.input import TextFieldState
            from pythonx.compose.material3 import TextField

            TextField(text_state=TextFieldState("hi"))
        """, "text_state", "[call-overload]")
        self.assertFails("""
            from pythonx.compose.foundation.text.input import TextFieldState

            n: int = TextFieldState("hi").text
        """, "[assignment]")

    def test_a_kotlin_spelled_module_function_fails(self):
        self.assertFails("""
            from pythonx.compose.layout import fillMaxWidth
        """, "fillMaxWidth", "[attr-defined]")

    def test_compose_extended_1_13_0_rc01_ext_3_surface_type_checks(self):
        """Issues #127, #130, #167: stubs generated from `org.thisisthepy.compose.*:1.13.0-rc01-ext.3` carry the
        fork's Material 3 declarations (`ButtonGroup` with its `overflow_indicator`,
        `MaterialTheme(motion_scheme=...)`) and type `BoxWithConstraintsScope.constraints` as `_Constraints`.
        `MaterialTheme.LocalMotionScheme` of 1.11.1-ext.2 is not in this version's stubs."""
        self.assertPasses("""
            from pythonx.compose.layout import BoxWithConstraintsScope
            from pythonx.compose.material3 import ButtonGroup, MaterialTheme, MotionScheme
            from pythonx.compose.ui.unit import Constraints

            def check(scope: BoxWithConstraintsScope, motion: MotionScheme) -> int:
                c = Constraints(min_width=0, max_width=100)
                MaterialTheme(motion_scheme=motion, content=lambda: None)
                ButtonGroup(overflow_indicator=lambda menu_state: None, content=lambda group_scope: None)
                return scope.constraints.max_width + c.max_width
        """)
        self.assertFails("""
            from pythonx.compose.material3 import MaterialTheme

            MaterialTheme.LocalMotionScheme
        """, "LocalMotionScheme", "[attr-defined]")

    def test_default_and_main_coroutine_scopes_type_check(self):
        """Issue #94: `DefaultCoroutineScope` and `MainCoroutineScope` import from `pythonx.compose.runtime`."""
        self.assertPasses("""
            from pythonx.compose.runtime import DefaultCoroutineScope, MainCoroutineScope

            s1: object = DefaultCoroutineScope()
            s2: object = MainCoroutineScope()
        """)
        self.assertFails("""
            from pythonx.compose.runtime import DefaultCoroutineScope

            DefaultCoroutineScope(1)
        """, "Too many arguments")

    def test_light_and_dark_color_scheme_type_check(self):
        """Issue #135 (python-multiplatform #309): `light_color_scheme` and `dark_color_scheme`
        have all 48 parameters defaulted and return `ColorScheme`."""
        self.assertPasses("""
            from pythonx.compose.material3 import ColorScheme, MaterialTheme, dark_color_scheme, light_color_scheme
            from pythonx.compose.ui.graphics import Color

            light: ColorScheme = light_color_scheme()
            dark: ColorScheme = dark_color_scheme(primary=Color(0xFF123456), surface_tint=Color(0xFF654321))
            MaterialTheme(color_scheme=light, content=lambda: None)
            MaterialTheme(color_scheme=dark, content=lambda: None)
        """)
        self.assertFails("""
            from pythonx.compose.material3 import light_color_scheme

            light_color_scheme(no_such_color=None)
        """, "no_such_color", "[call-arg]")
        self.assertFails("""
            from pythonx.compose.material3 import light_color_scheme

            n: int = light_color_scheme()
        """, "ColorScheme", "[assignment]")

    def test_design_systems_and_layered_material3_type_check(self):
        """Issue #54: `pythonx.compose.material3` merges `org.thisisthepy.compose.material3`
        (`Material3DesignSystem`, `material_design_system`, `MaterialButton`) in front of
        `androidx.compose.material3`, and the other design systems (`designsystem`, `breeze`,
        `cupertino`, `deepin`, `fluent`, `gnome`, `liquidglass`) carry their `1.13.0-rc01-ext.3` stubs."""
        self.assertPasses("""
            from pythonx.compose.breeze import BreezeDesignSystem
            from pythonx.compose.cupertino import CupertinoDesignSystem
            from pythonx.compose.deepin import DeepinDesignSystem
            from pythonx.compose.designsystem import (
                ButtonVariant,
                DesignSystem,
                LocalDesignTheme,
                MaterialRole,
                ShapeRole,
                SystemTheme,
            )
            from pythonx.compose.fluent import FluentDesignSystem
            from pythonx.compose.gnome import GnomeDesignSystem
            from pythonx.compose.ui.graphics import Shape
            from pythonx.compose.liquidglass import CapsuleShape, ContinuousCornerShape, GlassLayer, LiquidGlass, LiquidGlassDesignSystem
            from pythonx.compose.material3 import (
                Material3DesignSystem,
                MaterialButton,
                Text,
                material_design_system,
            )

            def check(variant: ButtonVariant, shape_role: ShapeRole, material_role: MaterialRole) -> None:
                m3: Material3DesignSystem = Material3DesignSystem.Dark
                m3_custom: Material3DesignSystem = material_design_system(is_dark=True)
                breeze: DesignSystem = BreezeDesignSystem.Light
                cupertino: CupertinoDesignSystem = CupertinoDesignSystem.Dark
                deepin: DeepinDesignSystem = DeepinDesignSystem.Light
                fluent: FluentDesignSystem = FluentDesignSystem.Dark
                gnome: GnomeDesignSystem = GnomeDesignSystem.Light
                shape: ContinuousCornerShape = CapsuleShape
                other_shape: ContinuousCornerShape = ContinuousCornerShape(12.0).inset(2.0)
                lift: float = LiquidGlass.LIFT
                MaterialButton(variant=variant, on_click=lambda: None, content=lambda s: Text("hi"))
                glass: DesignSystem = LiquidGlassDesignSystem.Light
                theme: SystemTheme = SystemTheme(glass)
                button_shape: Shape = glass.rules.button(variant, theme).shape
                LocalDesignTheme
                GlassLayer(material=cupertino.rules.material(material_role, SystemTheme(cupertino)), shape=cupertino.shape(shape_role), content=lambda s: Text("glass"))
        """)
        self.assertFails("""
            from pythonx.compose.breeze import BreezeDesignSystem

            n: int = BreezeDesignSystem.Dark
        """, "BreezeDesignSystem", "[assignment]")
        self.assertFails("""
            from pythonx.compose.cupertino import CupertinoDesignSystem

            CupertinoDesignSystem.Dark.motion
        """, "motion", "[attr-defined]")  # since 1.13.0-rc01-ext.3 what a control looks like is in `rules`


if __name__ == "__main__":
    unittest.main()
