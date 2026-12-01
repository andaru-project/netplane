# SPDX-License-Identifier: Apache-2.0
"""Every user-facing text of the integration goes through Home Assistant's translations.

Offline and static: parses the integration's source, so Home Assistant need not be installed.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
import unittest

INTEGRATION = Path(__file__).resolve().parent.parent / "custom_components" / "netplane"
STRINGS = json.loads((INTEGRATION / "strings.json").read_text(encoding="utf-8"))


def _literal(node: ast.AST | None) -> bool:
    """A str literal or an f-string: text written in the code rather than looked up."""
    return isinstance(node, ast.JoinedStr) or (isinstance(node, ast.Constant) and isinstance(node.value, str))


def _modules() -> list[tuple[Path, ast.Module]]:
    return [(p, ast.parse(p.read_text(encoding="utf-8"), filename=str(p))) for p in sorted(INTEGRATION.glob("*.py"))]


class TranslationsTest(unittest.TestCase):
    def test_no_hard_coded_names_or_messages(self) -> None:
        found = []
        for path, tree in _modules():
            for node in ast.walk(tree):
                where = f"{path.name}:{getattr(node, 'lineno', '?')}"
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for t in targets:
                        if getattr(t, "attr", getattr(t, "id", None)) == "_attr_name" and _literal(node.value):
                            found.append(f"{where}: _attr_name is a literal; use _attr_translation_key")
                elif isinstance(node, ast.Call):
                    for kw in node.keywords:
                        if kw.arg == "name" and _literal(kw.value):
                            found.append(f"{where}: name= is a literal; use translation_key")
                elif isinstance(node, ast.FunctionDef) and node.name == "name":
                    if any(isinstance(r, ast.Return) and _literal(r.value) for r in ast.walk(node)):
                        found.append(f"{where}: name property returns a literal; use _attr_translation_key")
                elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                    # Whatever the integration raises can reach the user, so its message comes from strings.json.
                    if node.exc.args or not any(kw.arg == "translation_key" for kw in node.exc.keywords):
                        found.append(f"{where}: exception has a message instead of translation_key")
        self.assertEqual(found, [])

    def test_translation_keys_exist(self) -> None:
        missing = []
        for path, tree in _modules():
            for node in ast.walk(tree):
                where = f"{path.name}:{getattr(node, 'lineno', '?')}"
                targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
                if isinstance(node, (ast.Assign, ast.AnnAssign)) and any(
                    getattr(t, "attr", getattr(t, "id", None)) == "_attr_translation_key" for t in targets
                ):
                    key = getattr(node.value, "value", None)
                    if key not in STRINGS.get("entity", {}).get(path.stem, {}):
                        missing.append(f"{where}: entity.{path.stem}.{key}")
                elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                    for kw in node.exc.keywords:
                        key = getattr(kw.value, "value", None)
                        if kw.arg == "translation_key" and key not in STRINGS.get("exceptions", {}):
                            missing.append(f"{where}: exceptions.{key}")
                elif isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "async_abort":
                    for kw in node.keywords:
                        key = getattr(kw.value, "value", None)
                        if kw.arg == "reason" and key not in STRINGS["config"]["abort"]:
                            missing.append(f"{where}: config.abort.{key}")
                elif (
                    path.name == "config_flow.py"
                    and isinstance(node, ast.Return)
                    and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                ):
                    # _probe returns the error key the form shows.
                    if node.value.value not in STRINGS["config"]["error"]:
                        missing.append(f"{where}: config.error.{node.value.value}")
        self.assertEqual(missing, [])

    def test_english_translation_matches_strings(self) -> None:
        en = json.loads((INTEGRATION / "translations" / "en.json").read_text(encoding="utf-8"))
        self.assertEqual(en, STRINGS)


if __name__ == "__main__":
    unittest.main()
