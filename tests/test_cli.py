import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Commands(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = self.root / "data"

    def call(self, args, stdin="", fail=False):
        result = subprocess.run([sys.executable, "-X", "utf8", "-m", "budget_app",
                                 "-data-dir", str(self.data), *args.split()],
                                input=stdin, encoding="utf8", capture_output=True)
        self.assertEqual(result.returncode, int(fail), result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        if fail:
            self.assertIn("[힌트]", result.stderr)
        return result.stdout

    def add(self):
        output = self.call("add", "2026-12-15\nexpense\nkids_education\n30000\n교재, 책\n학원,책\n")
        return output.split("id=")[1].strip()

    def test_crud(self):
        key = self.add()
        self.call("add", "2026-12-10\nincome\nsalary\n50000\n\n\n")
        self.assertIn(key, self.call("list -limit 1"))
        self.call(f"update -id {key} -amount 35000 -memo 영어 -tags 학원,영어")
        query = ("search -from 2026-12-15 -to 2026-12-15 -type expense "
                 "-category kids_education -q 영어 -tag 학원")
        self.assertIn("35000", self.call(query))
        self.call("budget set -month 2026-12 -amount 20000")
        self.assertIn("20000", self.call("budget get -month 2026-12"))
        report = self.call("summary -month 2026-12 -top 1")
        for part in ["잔액 15000", "175.0%", "경고", "1) kids_education 35000"]:
            self.assertIn(part, report)
        self.call("category remove -name kids_education", fail=True)
        self.call("delete -id " + key)
        self.assertIn("데이터 없음", self.call(query))
        self.call("category add", "books\n")
        self.assertIn("books", self.call("category list"))
        self.call("category remove -name books")
        self.assertIn("데이터 없음", self.call("summary -month 2026-01"))

    def test_errors(self):
        for args in ["list -limit 0", "delete -id bad", "update -id bad -amount 2",
                     "summary -month 2026-13", "search -from 2026-01-02 -to 2026-01-01",
                     "export -out bad.csv", "list --limit 2"]:
            self.call(args, fail=True)
        self.call("add", "2026-02-30\n", fail=True)

    def test_exchange(self):
        self.add()
        path = self.root / "test.csv"
        self.call(f"export -out {path} -month 2026-12")
        self.call(f"export -out {path} -month 2026-12", fail=True)
        self.data = self.root / "other"
        self.call(f"import -from {path}")
        self.assertIn("교재, 책", self.call("list"))
        with path.open("a", encoding="utf8") as file:
            file.write("2026-01-02,expense,food,-5,,\n")
        self.call(f"import -from {path}", fail=True)
        self.assertEqual(self.call("list").count("TX-"), 1)

    def test_help(self):
        for cmd in ["backup", "repeat", "repeat add", "repeat run", "", "add", "list", "update", "delete", "search", "summary",
                    "budget", "budget set", "budget get", "category", "category add",
                    "category remove", "category list", "import", "export"]:
            self.assertIn("-help", self.call(cmd + " -help"))

    def test_bonus(self):
        from zipfile import ZipFile
        self.call("repeat add", "2026-01-31\nexpense\nliving\n50000\n월세\n집\n")
        self.call("category remove -name living", fail=True)
        self.assertIn("1 건", self.call("repeat run -month 2026-02"))
        self.assertIn("0 건", self.call("repeat run -month 2026-02"))
        listing = self.call("list")
        self.assertIn("2026-02-28", listing)
        self.assertIn(" | ", listing)
        self.call("backup")
        with ZipFile(next(self.data.glob("backup-*.zip"))) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(len(archive.namelist()), 4)
