"""Exit codes and the single error type the CLI turns into a message and a code."""

EXIT_OK = 0
EXIT_USAGE = 1
EXIT_BACKEND_MISSING = 2
EXIT_BACKEND_FAILED = 3
EXIT_TIMEOUT = 4
EXIT_NO_TRANSCRIPT = 5
EXIT_TOO_LONG = 6


class InvokationError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message
