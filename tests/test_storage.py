import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from budget_app.models import DEFAULT_CATEGORIES, Transaction
from budget_app.storage import JournalStore


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = JournalStore(self.root)
        self.item = Transaction("2026-12-20", "expense", "kids_education",
                                30000, "수학 교재", ("학교", "교재"))

    def test_initialize(self):
        self.assertEqual(len(list(self.root.glob("*.jsonl"))), 3)
        self.store.categories.write_text("", encoding="utf-8")
        self.assertEqual(JournalStore(self.root).load_categories(), DEFAULT_CATEGORIES)
        self.store.save_categories({"books": "도서"})
        self.assertEqual(JournalStore(self.root).load_categories(), {"books": "도서"})

    def test_budget(self):
        self.store.set_budget("2026-12", 100000)
        self.store.set_budget("2026-11", 200000)
        self.store.set_budget("2026-12", 50000)
        reopened = JournalStore(self.root)
        self.assertEqual(reopened.get_budget("2026-12"), 50000)
        self.assertEqual(reopened.get_budget("2026-11"), 200000)
        self.assertIsNone(reopened.get_budget("2026-10"))
        for month, amount in [("2026-13", 10), ("2026-12", 0)]:
            with self.assertRaises(ValueError):
                reopened.set_budget(month, amount)

    def test_order_and_changes(self):
        later = replace(self.item, id="b", date="2026-12-25")
        self.store.save(later)
        self.store.save(self.item)
        self.assertEqual(list(JournalStore(self.root).entries()), [later, self.item])
        moved = replace(self.item, date="2026-12-26")
        self.store.save(moved, update=True)
        self.assertEqual(list(self.store.entries()), [moved, later])
        self.store.delete(later.id)
        self.assertEqual(list(self.store.entries()), [moved])

    def test_invalid_operations(self):
        self.store.save(self.item)
        with self.assertRaises(ValueError):
            self.store.save(self.item)
        with self.assertRaises(ValueError):
            self.store.save(replace(self.item, id="b", category="unknown"))
        with self.assertRaises(ValueError):
            self.store.delete("missing")
        with self.assertRaises(ValueError):
            self.store.save(replace(self.item, id="missing"), update=True)
        self.assertEqual(list(self.store.entries()), [self.item])

    def test_lazy_read_and_corruption(self):
        self.store.save(self.item)
        path = self.store.transactions
        with path.open("a", encoding="utf-8") as stream:
            stream.write("{broken\n")
        original = path.read_bytes()
        rows = self.store.entries()
        self.assertEqual(next(rows), self.item)
        with self.assertRaisesRegex(ValueError, "2행"):
            next(rows)
        with self.assertRaises(ValueError):
            self.store.delete(self.item.id)
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse(list(self.root.glob("*.tmp")))

    def test_replace_failure(self):
        self.store.save(self.item)
        with patch("budget_app.storage.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.store.save(replace(self.item, amount=100), update=True)
        self.assertEqual(list(self.store.entries()), [self.item])
        self.assertFalse(list(self.root.glob("*.tmp")))
