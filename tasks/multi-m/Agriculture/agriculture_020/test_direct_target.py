#!/usr/bin/env python3
"""Regression tests for agriculture_020's ``direct_target()``.

Run:  python3 tasks/multi-m/Agriculture/agriculture_020/test_direct_target.py

``verify.py`` exits at import time unless ``GROCY_CONTAINER`` / ``RECIPYA_CONTAINER`` are set, so
this module fills in placeholders before loading it. That keeps the verifier a single file (the
harness loads ``verify.py`` by path and digests it) instead of extracting the matcher into a new
module just to make it importable.
"""

import importlib.util
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("GROCY_CONTAINER", "unused-by-this-test")
os.environ.setdefault("RECIPYA_CONTAINER", "unused-by-this-test")

_spec = importlib.util.spec_from_file_location("agriculture_020_verify", Path(__file__).with_name("verify.py"))
verify = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(verify)
direct_target = verify.direct_target


class Issue21ReportedNames(unittest.TestCase):
    def test_compound_products_are_not_direct_vegetables(self):
        self.assertIsNone(direct_target("Diced Potatoes With Onion"))
        self.assertIsNone(direct_target("Organic Wild Mushroom Chicken Sausage"))

    def test_plain_products_still_match(self):
        self.assertEqual(direct_target("Onion"), "onion")
        self.assertEqual(direct_target("Chestnut Mushrooms"), "mushrooms")


class SeededGrocyProducts(unittest.TestCase):
    """Names exported from the mw-grocy image (products table, 359 rows)."""

    def test_compound_products_seeded_as_distractors(self):
        for name in (
            "Diced Potatoes With Onion",                     # #31
            "Organic Wild Mushroom Chicken Sausage",          # #59
            "Natural Roasted Red Pepper & Tomato Bisque",     # #143
            "Mrs. T'S, Mozzarella, Tomato & Basil",           # #235
            "Zucchini Fritters",
            "Eggplant Parmesan",
        ):
            with self.subTest(name=name):
                self.assertIsNone(direct_target(name))

    def test_direct_products_seeded_in_stock(self):
        for name, target in (
            ("Chestnut Mushrooms", "mushrooms"),              # #25
            ("Cherry Tomatoes By Sainsburys", "fresh tomatoes"),  # #39
            ("Large flat mushrooms", "mushrooms"),            # #342
        ):
            with self.subTest(name=name):
                self.assertEqual(direct_target(name), target)

    def test_processed_products_stay_excluded(self):
        for name in (
            "Tomato Sauce",
            "Stewed Tomatoes",
            "Italian Style Diced Tomatoes",
            "Diced In Tomato Juice",
            "Tomato & Gorgonzola pasta sauce",
            "M&S smoked tomato sauce",
            "Mackerel In Tomato Sauce",
            "Onion Soup Dip Mix",
            "Spring onion",
            "Spring onions",
        ):
            with self.subTest(name=name):
                self.assertIsNone(direct_target(name))


class CanonicalAndAliasNames(unittest.TestCase):
    def test_canonical_names_from_description(self):
        for name, target in (
            ("Zucchini", "zucchini"),
            ("Eggplant", "eggplant"),
            ("Onion", "onion"),
            ("Mushrooms", "mushrooms"),
            ("Fresh Tomatoes", "fresh tomatoes"),
        ):
            with self.subTest(name=name):
                self.assertEqual(direct_target(name), target)

    def test_direct_aliases(self):
        self.assertEqual(direct_target("Courgette"), "zucchini")
        self.assertEqual(direct_target("Aubergine"), "eggplant")

    def test_diced_is_not_blanket_excluded(self):
        self.assertEqual(direct_target("Diced Onion"), "onion")
        self.assertEqual(direct_target("Diced Zucchini"), "zucchini")
        self.assertIsNone(direct_target("Diced Tomatoes"))

    def test_empty_and_missing(self):
        self.assertIsNone(direct_target(""))
        self.assertIsNone(direct_target(None))
        self.assertIsNone(direct_target("Banana Blueberry Blackberry Oatmeal"))


class RecipyaIngredientNames(unittest.TestCase):
    """Ingredient lines of the seeded 'Layered Zucchini Casserole' (recipe 288)."""

    def test_all_five_vegetables_of_the_seeded_recipe(self):
        for name, target in (
            ("5 small zucchini, sliced", "zucchini"),
            ("1 eggplant, cubed", "eggplant"),
            ("1 large onion, sliced", "onion"),
            ("1 lb. fresh mushrooms, sliced", "mushrooms"),
            ("2 c. fresh tomatoes, crushed", "fresh tomatoes"),
        ):
            with self.subTest(name=name):
                self.assertEqual(direct_target(name), target)

    def test_other_real_ingredient_lines(self):
        for name, target in (
            ("2 large zucchini", "zucchini"),
            ("4 c. shredded zucchini", "zucchini"),
            ("2 courgettes, cut into 2 cm chunks", "zucchini"),
            ("1 large aubergine, cut into 2 cm chunks", "eggplant"),
            ("1 onion (medium), chopped", "onion"),
            ("2 medium onions (more if more meat is used)", "onion"),
            ("2 large, chopped onions", "onion"),
            ("1 (8 oz.) pkg. fresh mushrooms, chopped", "mushrooms"),
            ("2 c. fresh sliced mushrooms (6 oz.)", "mushrooms"),
            ("36 cherry tomatoes", "fresh tomatoes"),
            ("1 large fresh tomato, chopped", "fresh tomatoes"),
        ):
            with self.subTest(name=name):
                self.assertEqual(direct_target(name), target)

    def test_ingredient_lines_that_are_not_the_vegetable(self):
        for name in (
            "1/8 tsp. onion salt",
            "1 tsp. onion juice",
            "1 Tbsp. onion flakes",
            "2 cans of beef or mushroom gravy",
            "1 can mushroom soup",
            "1 Tbsp. tomato paste",
            "2 c. tomato juice",
        ):
            with self.subTest(name=name):
                self.assertIsNone(direct_target(name))


if __name__ == "__main__":
    unittest.main(verbosity=2)
