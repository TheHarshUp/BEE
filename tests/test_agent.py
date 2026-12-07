
import unittest
from unittest.mock import MagicMock, patch

from bee.agent import Agent


class TestAgent(unittest.TestCase):

    @patch("bee.agent.LLM")
    def setUp(self, mock_llm):
        self.agent = Agent()
        self.agent.llm = mock_llm.return_value
        self.agent.memory = MagicMock()
        self.agent.tools = MagicMock()

    def test_invalid_json_retries(self):
        self.agent.llm.generate.side_effect = [
            "not valid json",
            '{"tool":"none","args":{},"response":"Recovered"}',
        ]

        with patch("bee.agent.console.print"):
            self.agent.handle_chat("Hello")

        self.assertEqual(self.agent.llm.generate.call_count, 2)

    def test_tool_call_limit(self):
        self.agent.llm.generate.return_value = (
            '{"tool":"list_project","args":{},"response":null}'
        )

        with patch("bee.agent.console.print"):
            self.agent.handle_chat("List project files")

        self.assertEqual(
            self.agent.llm.generate.call_count,
            self.agent.MAX_TOOL_CALLS,
        )


if __name__ == "__main__":
    unittest.main()
