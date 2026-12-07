
import tempfile
import unittest
from pathlib import Path

from bee.filesystem import FileSystem


class TestFileSystem(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.fs = FileSystem()
        self.fs.cwd = Path(self.temp_dir.name).resolve()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_write_and_read_file(self):
        self.fs.write_file("hello.txt", "BEE works")
        self.assertEqual(
            self.fs.read_file("hello.txt"),
            "BEE works",
        )

    def test_edit_file(self):
        self.fs.write_file("hello.txt", "Hello BEE")
        self.fs.edit_file("hello.txt", "Hello", "Welcome")

        self.assertEqual(
            self.fs.read_file("hello.txt"),
            "Welcome BEE",
        )

    def test_edit_rejects_ambiguous_text(self):
        self.fs.write_file("hello.txt", "BEE BEE")

        with self.assertRaises(ValueError):
            self.fs.edit_file("hello.txt", "BEE", "AI")

    def test_path_traversal_is_blocked(self):
        with self.assertRaises(PermissionError):
            self.fs.write_file("../outside.txt", "blocked")

    def test_exists_and_is_dir(self):
        self.fs.write_file("hello.txt", "test")
        (self.fs.cwd / "folder").mkdir()

        self.assertTrue(self.fs.exists("hello.txt"))
        self.assertTrue(self.fs.is_dir("folder"))

    def test_search_project(self):
        self.fs.write_file("hello.py", "def bee_agent():\n    pass")

        result = self.fs.search_project("bee_agent")

        self.assertIn("hello.py", result)
        self.assertIn("bee_agent", result)


if __name__ == "__main__":
    unittest.main()
