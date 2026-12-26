"""Run with Python 3.11+ and PHP CLI with pdo_sqlite. No running apps required."""

import hashlib
import importlib.util
import os
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any
from unittest.mock import patch


def local_exec(container, *args, timeout=20):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return result.returncode, result.stdout, result.stderr


class GrocyRecipeTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("php"), "requires PHP CLI")
    def test_accented_recipe_and_shopping_note(self):
        if "pdo_sqlite" not in subprocess.check_output(["php", "-m"], text=True).splitlines():
            self.skipTest("requires pdo_sqlite")
        spec = importlib.util.spec_from_file_location(
            "verify", Path(__file__).with_name("verify.py")
        )
        assert spec is not None and spec.loader is not None
        verifier: Any = importlib.util.module_from_spec(spec)
        with patch.dict(os.environ, GROCY_CONTAINER="grocy", RECIPYA_CONTAINER="recipya"):
            spec.loader.exec_module(verifier)

        name = "Provençal Ratatouille"
        ingredients = ["zucchini", "eggplant", "onion", "tomato", "pepper"]
        with tempfile.TemporaryDirectory() as tmp:
            verifier.GROCY_DB = str(Path(tmp) / "grocy.db")
            with closing(sqlite3.connect(verifier.GROCY_DB)) as db, db:
                db.executescript("""
                    CREATE TABLE recipes (id, name, picture_file_name);
                    CREATE TABLE products (id, name);
                    CREATE TABLE recipes_pos (recipe_id, product_id, amount);
                    CREATE TABLE stock (product_id, amount);
                    CREATE TABLE shopping_list (id, product_id, amount, note);
                """)
                db.execute("INSERT INTO recipes VALUES (1, ?, 'dish.jpg')", (name,))
                db.executemany("INSERT INTO products VALUES (?, ?)", enumerate(ingredients, 1))
                db.execute("INSERT INTO recipes_pos SELECT 1, id, 1 FROM products")
                db.execute("INSERT INTO stock SELECT id, 5 FROM products WHERE id != 1")
                db.execute(
                    "INSERT INTO shopping_list VALUES (1, 1, 5, ?)",
                    (f"Bistrot Provençal — {name}",),
                )

            verifier.docker_exec = local_exec
            verifier._recipya_ok = True
            verifier._recipya_candidates = [
                {"name": name, "ingredients": ingredients, "targets": set(ingredients)}
            ]
            verifier.check_2_grocy_recipe_matches_upstream()
            self.assertTrue(verifier._grocy_ok, verifier._checks)

            image = Path(tmp) / "dish.jpg"
            image.write_bytes(b"fixture")
            verifier.SOURCE_IMAGE = str(image)
            verifier.EXPECTED_SOURCE_SHA256 = hashlib.sha256(image.read_bytes()).hexdigest()
            with (
                patch.object(
                    verifier, "read_grocy_recipe_picture", return_value=image.read_bytes()
                ),
                patch.object(verifier, "llm_compare_images", return_value=(True, "fixture")),
            ):
                verifier.check_3_actual_grocy_picture_matches()
            verifier.check_4_exact_conditional_shopping_plan()
            self.assertEqual(
                [passed for _, _, passed, _ in verifier._checks], [True] * 3, verifier._checks
            )


if __name__ == "__main__":
    unittest.main()
