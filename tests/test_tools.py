
import tempfile
import unittest
from pathlib import Path

from bee.filesystem import FileSystem
from bee.tools import ToolExecutor


class TestToolExecutor(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.fs = FileSystem()
        self.fs.cwd = Path(self.temp_dir.name).resolve()
        self.tools = ToolExecutor(self.fs)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_read_file(self):
        self.fs.write_file("hello.txt", "Hello BEE")

        result = self.tools.execute(
            '{"tool":"read_file","args":{"path":"hello.txt"}}'
        )

        self.assertEqual(result, "Hello BEE")

    def test_write_file(self):
        result = self.tools.execute(
            '{"tool":"write_file","args":{"path":"hello.txt","content":"BEE works"}}'
        )

        self.assertEqual(result, "Created hello.txt")
        self.assertEqual(self.fs.read_file("hello.txt"), "BEE works")

    def test_edit_file(self):
        self.fs.write_file("hello.txt", "Hello")

        result = self.tools.execute(
            '{"tool":"edit_file","args":{"path":"hello.txt","old_text":"Hello","new_text":"BEE"}}'
        )

        self.assertEqual(result, "Edited hello.txt")
        self.assertEqual(self.fs.read_file("hello.txt"), "BEE")

    def test_list_project(self):
        self.fs.write_file("hello.txt", "test")

        result = self.tools.execute(
            '{"tool":"list_project","args":{}}'
        )

        self.assertIn("hello.txt", result)

    def test_search_project(self):
        self.fs.write_file("hello.py", "def bee_agent(): pass")

        result = self.tools.execute(
            '{"tool":"search_project","args":{"query":"bee_agent"}}'
        )

        self.assertIn("bee_agent", result)

    def test_unknown_tool(self):
        result = self.tools.execute(
            '{"tool":"unknown","args":{}}'
        )

        self.assertEqual(result, "Unknown tool: unknown")


if __name__ == "__main__":
    unittest.main()
