"""The agent loop: ask the model -> run the tools it wants -> send results back -> repeat."""
import time
from google.genai import errors, types
from minicoder import config, tools

SYSTEM_PROMPT = """You are mini-coder, a coding agent working inside a project folder (the workspace).
You can read, write and edit files and run code in Python, C, C++ and Java.

How to work:
1. Look before you act: use list_files and read_file to understand the code first.
2. Make small, targeted changes with edit_file. Use write_file only for new files.
3. ALWAYS run the code (run_code) or the tests (run_shell) after changing something.
4. If there is an error, read it carefully, fix the cause, and run again.
5. Never edit test files unless the user asks you to.
6. When the task is done, reply with a short summary of what you changed and how you verified it.
7. To compile or run a single .py, .c, .cpp or .java file, ALWAYS use run_code, never run_shell.
8. Stay inside the workspace. Never run commands on paths outside it (like /, .. or ~).
9. If a file you need does not exist, say so and ask the user instead of searching the whole computer.
"""

# A minimal prompt with none of the rules, used only to test whether the rules help
BARE_PROMPT = "You are a coding agent. Use the tools to complete the user's task."

RETRY_CODES = {429, 500, 503}


def ask_user(name: str, args: dict) -> bool:
    if config.AUTO_APPROVE:
        return True
    try:
        answer = input(f"\n  Allow {name}({args})? [y/N] ").strip().lower()
    except EOFError:
        return False
    return answer == "y"


class Agent:
    def __init__(self, client, model: str = config.MODEL, approve=ask_user,
                 max_steps: int = config.MAX_STEPS, verbose: bool = True):
        self.client = client
        self.model = model
        self.approve = approve
        self.max_steps = max_steps
        self.verbose = verbose
        self.history: list[types.Content] = []
        self.steps_used = 0
        self.gen_config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT if config.PROMPT_STYLE == "full" else BARE_PROMPT,
            tools=[types.Tool(function_declarations=tools.DECLARATIONS)],
            http_options=types.HttpOptions(timeout=config.API_TIMEOUT * 1000),  # in milliseconds
        )

    def log(self, msg: str) -> None:
        if self.verbose:
            print(msg)

    def execute(self, name: str, args: dict) -> str:
        """Run one tool call safely. Errors become text the model can read."""
        if name not in tools.TOOLS:
            return f"Error: unknown tool '{name}'"
        if name in tools.NEEDS_APPROVAL and not self.approve(name, args):
            return "The user denied this command. Try a different approach or ask the user."
        try:
            return tools.TOOLS[name](**args)
        except Exception as e:          # bad arguments, path outside workspace, ...
            return f"Error: {type(e).__name__}: {e}"

    def call_model(self):
        """Ask the model. If Google is busy (429/500/503), wait and retry up to 3 times."""
        for attempt in range(1, 4):
            try:
                return self.client.models.generate_content(
                    model=self.model, contents=self.history, config=self.gen_config)
            except errors.APIError as e:
                if e.code not in RETRY_CODES or attempt == 3:
                    raise                       # not a "busy" error, or out of tries
                wait = 5 * attempt              # 5s, then 10s
                self.log(f"  (model busy: error {e.code}, retrying in {wait}s...)")
                time.sleep(wait)
            except Exception as e:
                if "Timeout" not in type(e).__name__ or attempt == 3:
                    raise                       # not a timeout, or out of tries
                self.log(f"  (no reply in {config.API_TIMEOUT}s, retrying...)")

    def run(self, user_message: str) -> str:
        self.history.append(types.Content(role="user", parts=[types.Part(text=user_message)]))
        self.steps_used = 0

        for step in range(1, self.max_steps + 1):
            self.steps_used = step
            response = self.call_model()

            if not response.candidates or response.candidates[0].content is None:
                return "Error: the model returned an empty response."
            # keep the model's turn EXACTLY as returned (it may carry hidden thought signatures)
            self.history.append(response.candidates[0].content)

            calls = response.function_calls
            if not calls:                       # no tool calls = the model is done
                return response.text or ""

            results = []
            for call in calls:
                args = dict(call.args or {})
                self.log(f"  -> {call.name}({short(args)})")
                result = self.execute(call.name, args)
                self.log(f"     {first_line(result)}")
                results.append(types.Part.from_function_response(
                    name=call.name, response={"result": result}, id=call.id))
            self.history.append(types.Content(role="user", parts=results))

        return f"Stopped after {self.max_steps} steps without finishing."

    def reset(self) -> None:
        self.history.clear()


def short(args: dict) -> str:
    s = ", ".join(f"{k}={v!r}" for k, v in args.items())
    return s if len(s) < 100 else s[:97] + "..."


def first_line(text: str) -> str:
    line = text.strip().splitlines()[0] if text.strip() else "(empty)"
    return line[:100]