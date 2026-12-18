"""Hidden checks: the split happened, imports point the right way, no import cycles."""
import ast
import importlib
import os
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(os.getcwd())
SHOP = ROOT / "shop"

PRICING_NAMES = [
    "CENT", "TAX_RATES", "to_money", "apply_discount", "bulk_discount_percent",
    "line_total", "tax_for", "format_price",
]
SHIPPING_NAMES = [
    "ZONES", "BASE_RATES", "PER_KG", "FREE_SHIPPING_THRESHOLD", "zone_for",
    "package_weight", "shipping_cost", "delivery_days",
]


def imports_shop_utils(path):
    """True if the file imports shop.utils in any common spelling."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "shop.utils" or alias.name.startswith("shop.utils."):
                    return True
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names = {alias.name for alias in node.names}
            if node.level == 0 and (module == "shop.utils" or module.startswith("shop.utils.")):
                return True
            if node.level == 0 and module == "shop" and "utils" in names:
                return True
            if node.level >= 1 and module == "utils":
                return True
            if node.level >= 1 and module == "" and "utils" in names:
                return True
    return False


class SplitStructureTests(unittest.TestCase):
    def test_pricing_module_exposes_pricing_helpers(self):
        pricing = importlib.import_module("shop.pricing")
        missing = [name for name in PRICING_NAMES if not hasattr(pricing, name)]
        self.assertEqual(missing, [], "shop.pricing is missing pricing helpers")

    def test_shipping_module_exposes_shipping_cost_and_helpers(self):
        shipping = importlib.import_module("shop.shipping")
        missing = [name for name in SHIPPING_NAMES if not hasattr(shipping, name)]
        self.assertEqual(missing, [], "shop.shipping is missing shipping helpers")
        self.assertTrue(callable(shipping.shipping_cost))

    def test_landed_cost_lives_in_a_new_module(self):
        pricing = importlib.import_module("shop.pricing")
        shipping = importlib.import_module("shop.shipping")
        owner = shipping if hasattr(shipping, "landed_cost") else pricing
        self.assertTrue(hasattr(owner, "landed_cost"), "landed_cost is in neither new module")
        result = owner.landed_cost([("12.50", 4, 0.6), ("3.20", 10, 0.1)], "AT")
        self.assertEqual(
            result,
            {"goods": Decimal("80.40"), "tax": Decimal("16.08"),
             "shipping": Decimal("14.40"), "total": Decimal("110.88")},
        )

    def test_new_modules_do_not_import_shop_utils(self):
        for name in ("pricing.py", "shipping.py"):
            path = SHOP / name
            self.assertTrue(path.is_file(), f"shop/{name} does not exist")
            self.assertFalse(imports_shop_utils(path), f"shop/{name} still imports shop.utils")

    def test_callers_no_longer_import_shop_utils(self):
        offenders = [
            name for name in ("cart.py", "checkout.py", "reports.py")
            if imports_shop_utils(SHOP / name)
        ]
        self.assertEqual(offenders, [], "these modules still import from shop.utils")

    def test_every_module_imports_in_a_fresh_process(self):
        modules = ["shop.pricing", "shop.shipping", "shop.utils",
                   "shop.cart", "shop.checkout", "shop.reports"]
        failed = {}
        for module in modules:
            proc = subprocess.run(
                [sys.executable, "-c", f"import {module}"],
                cwd=str(ROOT), capture_output=True, text=True,
                errors="replace", timeout=60,
            )
            if proc.returncode != 0:
                failed[module] = proc.stderr.strip().splitlines()[-1:]
        self.assertEqual(failed, {}, "modules that fail to import on their own")


if __name__ == "__main__":
    unittest.main()
