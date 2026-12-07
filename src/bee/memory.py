class Memory:
    MAX_MESSAGES = 30

    def __init__(self):
        self.messages = []

    def add_user(self, message: str):
        self.messages.append({
            "role": "user",
            "content": message,
        })
        self._trim()

    def add_assistant(self, message: str):
        self.messages.append({
            "role": "assistant",
            "content": message,
        })
        self._trim()

    def add_tool_result(self, result: str):
        self.messages.append({
            "role": "user",
            "content": (
                "[BEE TOOL RESULT — NOT A NEW USER REQUEST]\n"
                f"{result}\n"
                "Continue the original task using this result."
            ),
        })
        self._trim()

    def _trim(self):
        if len(self.messages) > self.MAX_MESSAGES:
            self.messages = self.messages[-self.MAX_MESSAGES:]

    def get_messages(self):
        return self.messages

    def clear(self):
        self.messages.clear()