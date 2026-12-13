"""The Windows overlay changes windows only through `WinCanvas._act` (part 3, acceptance criterion 5; review 1, finding 9). Reads the
code's syntax trees, so it runs on any computer: no later change can call a window-changing function around `_act`, and none is
declared anywhere but in `_own_windows.py`."""

from __future__ import annotations

import ast
from pathlib import Path

LEAFPEEK = Path(__file__).resolve().parents[1] / "leafpeek"
OVERLAY = LEAFPEEK / "platform" / "win" / "overlay.py"
DECLARED_IN = LEAFPEEK / "platform" / "win" / "_own_windows.py"
CHANGING = {"CreateWindowExW", "SetWindowPos", "ShowWindow", "UpdateLayeredWindowIndirect", "DestroyWindow", "SetCapture",
            "UpdateLayeredWindow"}
UNUSED = {"UpdateLayeredWindow"}  # the overlay uses the Indirect form; the plain one may never appear outside _act either


def mentions(tree: ast.AST) -> list[tuple[str, int]]:
    """Every place a window-changing function is named: as a name, an attribute, or a string (as `getattr` would take it)."""
    found = []
    for node in ast.walk(tree):
        name = (node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute)
                else node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None)
        if name in CHANGING:
            found.append((name, node.lineno))
    return found


def act(tree: ast.AST) -> ast.FunctionDef:
    canvas = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == "WinCanvas")
    return next(n for n in canvas.body if isinstance(n, ast.FunctionDef) and n.name == "_act")


def test_the_overlay_names_a_window_changing_function_only_inside_act():
    tree = ast.parse(OVERLAY.read_text(encoding="utf-8"))
    inside = mentions(act(tree))
    assert {name for name, _ in inside} == CHANGING - UNUSED  # _act itself names each one it uses
    outside = sorted(set(mentions(tree)) - set(inside))
    assert not outside, f"call these only through WinCanvas._act: {outside}"


def test_a_window_changing_function_is_named_nowhere_else_in_leafpeek():
    found = {}
    for path in LEAFPEEK.rglob("*.py"):
        if path in (OVERLAY, DECLARED_IN):
            continue
        if names := mentions(ast.parse(path.read_text(encoding="utf-8"))):
            found[str(path.relative_to(LEAFPEEK))] = names
    assert not found, f"declare these only in _own_windows.py, and call them only through WinCanvas._act: {found}"


def test_the_check_finds_a_call_around_act(tmp_path):
    made_up = ast.parse("class WinCanvas:\n    def _act(self):\n        own.SetWindowPos\n"
                        "    def show(self):\n        getattr(own, 'ShowWindow')(1)\n        own.DestroyWindow(2)\n")
    assert sorted(set(mentions(made_up)) - set(mentions(act(made_up)))) == [("DestroyWindow", 6), ("ShowWindow", 5)]
