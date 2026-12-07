
import os

import requests
from dotenv import load_dotenv

load_dotenv()


class LLM:
    URL = os.getenv(
        "BEE_LLM_URL",
        "http://127.0.0.1:1234/v1/chat/completions",
    )

    MODEL = os.getenv(
        "BEE_MODEL",
        "qwen3.5-9b",
    )

    SYSTEM_PROMPT = """
You are BEE, an AI coding agent.

Available tools:
- read_file(path)
- write_file(path, content)
- edit_file(path, old_text, new_text)
- run_command(command)
- list_project()
- search_project(query)

Return only valid JSON:
{"tool":"none","args":{},"response":"Your actual answer"}

For tool calls:
{"tool":"tool_name","args":{...},"response":null}

Rules:
- Use tools when needed.
- Never invent tool results or claim an operation succeeded without evidence.
- Inspect source before explaining implementation.
- Use relative project paths.
- Never execute BEE slash commands through the system shell.
- After editing, inspect the changed file and run an appropriate check.
- Return one complete final answer, not an empty response.
"""

    def generate(self, messages):
        recent_messages = messages[-20:]

        all_messages = [
            {
                "role": "system",
                "content": self.SYSTEM_PROMPT,
            },
            *recent_messages,
        ]

        payload = {
            "model": self.MODEL,
            "messages": all_messages,
            "temperature": 0.1,
            "max_tokens": 1536,
            "stream": False,
        }

        response = requests.post(
            self.URL,
            json=payload,
            timeout=180,
        )

        response.raise_for_status()
        data = response.json()

        message = data["choices"][0]["message"]
        content = message.get("content")

        if isinstance(content, list):
            content = "".join(
                item.get("text", "")
                for item in content
                if isinstance(item, dict)
            )

        if not isinstance(content, str) or not content.strip():
            raise RuntimeError(
                f"LM Studio returned an empty response. "
                f"Response metadata: {data.get('choices')}"
            )

        return content.strip()
