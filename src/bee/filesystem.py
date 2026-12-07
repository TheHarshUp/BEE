
from pathlib import Path
import subprocess


class FileSystem:
    TIMEOUT = 120

    IGNORED_DIRS = {
        ".git",
        ".venv",
        "__pycache__",
        ".DS_Store",
        "dist",
        "build",
        ".env",
    }

    def __init__(self):
        self.cwd = Path.cwd().resolve()

    def _resolve_path(self, path: str) -> Path:
        if not isinstance(path, str) or not path.strip():
            raise ValueError("A valid relative path is required.")

        target = (self.cwd / path).resolve()

        try:
            target.relative_to(self.cwd)
        except ValueError:
            raise PermissionError(
                "Access outside the project directory is blocked."
            )

        return target

    def read_file(self, path: str) -> str:
        file_path = self._resolve_path(path)

        if not file_path.exists():
            raise FileNotFoundError(path)

        if file_path.is_dir():
            raise IsADirectoryError(path)

        return file_path.read_text(encoding="utf-8")

    def write_file(self, path: str, content: str):
        if not isinstance(content, str):
            raise TypeError("File content must be a string.")

        file_path = self._resolve_path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")

    def edit_file(self, path: str, old_text: str, new_text: str):
        if not isinstance(old_text, str) or not old_text:
            raise ValueError("Old text must be a non-empty string.")

        if not isinstance(new_text, str):
            raise TypeError("New text must be a string.")

        content = self.read_file(path)
        count = content.count(old_text)

        if count == 0:
            raise ValueError("Text to replace was not found.")

        if count > 1:
            raise ValueError(
                f"Ambiguous edit: found {count} occurrences. "
                "Provide more surrounding context."
            )

        updated_content = content.replace(old_text, new_text, 1)
        self.write_file(path, updated_content)

    def run_command(self, command: str) -> str:
        if not isinstance(command, str) or not command.strip():
            raise ValueError("A valid command is required.")

        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.cwd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.TIMEOUT,
            )

            output = result.stdout

            if result.stderr:
                output += "\n" + result.stderr

            output += f"\nCommand exited with code {result.returncode}"
            return output.strip()

        except subprocess.TimeoutExpired:
            return f"Command timed out after {self.TIMEOUT} seconds."

    def exists(self, path: str):
        return self._resolve_path(path).exists()

    def is_dir(self, path: str):
        return self._resolve_path(path).is_dir()

    def list_dir(self):
        return sorted(
            self.cwd.iterdir(),
            key=lambda item: (item.is_file(), item.name.lower()),
        )

    def _should_ignore(self, path: Path) -> bool:
        relative = path.relative_to(self.cwd)

        return (
            any(part in self.IGNORED_DIRS for part in relative.parts)
            or any(
                part.endswith(".egg-info")
                for part in relative.parts
            )
        )

    def list_project(self):
        files = []

        for path in self.cwd.rglob("*"):
            if not path.is_file() or self._should_ignore(path):
                continue

            files.append(str(path.relative_to(self.cwd)))

        return "\n".join(sorted(files))

    def search_project(self, query: str):
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        terms = [
            term.lower()
            for term in query.split()
            if term.strip()
        ]

        matches = []

        for path in self.cwd.rglob("*"):
            if not path.is_file() or self._should_ignore(path):
                continue

            try:
                lines = path.read_text(
                    encoding="utf-8"
                ).splitlines()
            except (UnicodeDecodeError, OSError):
                continue

            matched_lines = []

            for number, line in enumerate(lines, start=1):
                score = sum(
                    term in line.lower()
                    for term in terms
                )

                if score:
                    matched_lines.append((number, score))

            if matched_lines:
                total_score = sum(
                    score for _, score in matched_lines
                )

                matches.append(
                    (total_score, path, lines, matched_lines)
                )

        if not matches:
            return "No matches found."

        matches.sort(
            key=lambda item: (-item[0], str(item[1]).lower())
        )

        results = []

        for _, path, lines, matched_lines in matches[:20]:
            output = [str(path.relative_to(self.cwd))]

            shown_lines = set()

            for number, _ in matched_lines:
                start = max(1, number - 2)
                end = min(len(lines), number + 2)

                for line_number in range(start, end + 1):
                    if line_number not in shown_lines:
                        output.append(
                            f"  {line_number}: {lines[line_number - 1]}"
                        )
                        shown_lines.add(line_number)

            results.append("\n".join(output))

        return "\n\n".join(results)
