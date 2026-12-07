
import json

from rich.console import Console
from rich.panel import Panel

from bee.command import Command
from bee.command_loader import load_commands
from bee.context import CommandContext
from bee.filesystem import FileSystem
from bee.llm import LLM
from bee.memory import Memory
from bee.tools import ToolExecutor


console = Console()


class Agent:
    VERSION = "0.2.1"
    MAX_TOOL_CALLS = 12

    ALLOWED_TOOLS = {
        "none",
        "read_file",
        "write_file",
        "edit_file",
        "run_command",
        "list_project",
        "search_project",
    }

    def __init__(self):
        self.llm = LLM()
        self.memory = Memory()
        self.fs = FileSystem()

        self.context = CommandContext(
            console=console,
            agent=self,
            fs=self.fs,
        )

        self.tools = ToolExecutor(self.fs)
        self.commands = load_commands()

    def run(self):
        self.banner()

        while True:
            try:
                command = console.input("[yellow]bee > [/yellow]").strip()

                if not command:
                    continue

                if command.startswith("/"):
                    parts = command.split()
                    self.context.command = Command(
                        raw=command,
                        name=parts[0],
                        args=parts[1:],
                    )

                    handler = self.commands.get(
                        self.context.command.name
                    )

                    if handler:
                        handler(self.context)
                    else:
                        console.print(
                            f"Unknown command: "
                            f"{self.context.command.name}"
                        )
                else:
                    self.handle_chat(command)

            except KeyboardInterrupt:
                console.print("\nInterrupted.")
            except EOFError:
                console.print("\nGoodbye!")
                break

    @staticmethod
    def is_test_file(path):
        normalized = path.replace("\\", "/").strip("/")
        parts = normalized.lower().split("/")
        filename = parts[-1] if parts else ""

        return (
            filename.startswith("test_")
            or filename.endswith("_test.py")
            or "tests" in parts
        )

    @staticmethod
    def is_verification_command(command):
        command = command.lower()

        checks = (
            "pytest",
            "unittest",
            "compileall",
            "ruff check",
            "mypy",
            "pyright",
        )

        return any(check in command for check in checks)

    def handle_chat(self, command):
        self.memory.add_user(command)

        seen_calls = set()
        modified = False
        verified = False

        verification_keywords = {
            "fix", "debug", "bug", "error",
            "failure", "failing", "broken", "test",
        }

        requires_verification = any(
            word in command.lower()
            for word in verification_keywords
        )

        for _ in range(self.MAX_TOOL_CALLS):
            try:
                response = self.llm.generate(
                    self.memory.get_messages()
                )
            except Exception as e:
                console.print(f"\nLLM error: {e}\n")
                return

            try:
                data = json.loads(response)
            except (json.JSONDecodeError, TypeError):
                self.memory.add_tool_result(
                    "Invalid JSON response. Return only a valid "
                    "JSON object using the required tool protocol."
                )
                continue

            if not isinstance(data, dict):
                self.memory.add_tool_result(
                    "Response must be a JSON object."
                )
                continue

            tool_name = data.get("tool")
            args = data.get("args", {})

            if tool_name not in self.ALLOWED_TOOLS:
                self.memory.add_tool_result(
                    f"Invalid tool: {tool_name}. "
                    "Choose an available tool."
                )
                continue

            if not isinstance(args, dict):
                self.memory.add_tool_result(
                    "Tool args must be a JSON object."
                )
                continue

            if tool_name == "none":
                if modified and requires_verification and not verified:
                    self.memory.add_tool_result(
                        "Changes have not been verified. Run an "
                        "appropriate test or verification command."
                    )
                    continue

                final_response = data.get("response")

                if not isinstance(final_response, str) or not final_response.strip():
                    self.memory.add_tool_result(
                        "Provide a non-empty final response."
                    )
                    continue

                self.memory.add_assistant(final_response)
                console.print(f"\n🤖 {final_response}\n")
                return

            if tool_name in ("write_file", "edit_file"):
                path = args.get("path", "")

                if not isinstance(path, str) or not path:
                    self.memory.add_tool_result(
                        "A valid relative file path is required."
                    )
                    continue

                if self.is_test_file(path):
                    self.memory.add_tool_result(
                        "Modification blocked: do not modify test files."
                    )
                    continue

            signature = json.dumps(
                {"tool": tool_name, "args": args},
                sort_keys=True,
            )

            if signature in seen_calls:
                self.memory.add_tool_result(
                    "This exact tool call was already executed. "
                    "Use its previous result or choose another action."
                )
                continue
            
            seen_calls.add(signature)       
            if tool_name == "run_command":
                shell_command = args.get("command", "")
                console.print(
                    f"\n[yellow]BEE wants to execute:[/yellow]\n{shell_command}"
                )
                approval = console.input(
                    "[yellow]Allow execution? (y/n): [/yellow]"
                ).strip().lower()

                if approval != "y":
                    self.memory.add_tool_result(
                        "Command rejected by user. Do not execute it."
                    )
                    continue

            try:
                console.print(f"\n🔧 {tool_name}")

                result = self.tools.execute(response)

                if result:
                    console.print(f"{result}\n")

                if tool_name in ("write_file", "edit_file"):
                    modified = True
                    verified = False

                if tool_name == "run_command":
                    successful = "Command exited with code 0" in result

                    if successful and self.is_verification_command(
                        args.get("command", "")
                    ):
                        verified = True

                self.memory.add_tool_result(
                    f"Tool: {tool_name}\nResult:\n{result}"
                )

            except Exception as e:
                console.print(f"\nTool error: {e}\n")
                self.memory.add_tool_result(
                    f"Tool: {tool_name}\nError: {e}"
                )

        console.print(
            "\nAgent reached its tool-call limit. "
            "The task may be incomplete.\n"
        )

        
    def banner(self):
        console.print(
            Panel.fit(
                f"""
🐝 BEE

AI Coding Agent
Version {self.VERSION}
""",
                border_style="yellow",
                padding=(1, 2),
            )
        )

        console.print("Type /help to see available commands.\n")
