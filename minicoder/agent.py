"""The agent loop: ask the model -> run the tools it wants -> send results back -> repeat."""
from google.genai import types
from minicoder import config, tools

SYSTEM_PROMPT = """You are mini-coder, a coding agent working inside a project folder (the workspace).
You can read, write and edit files and run code in python,C,C++ and Java.

How to work:
1. Look before you act: use list_files and read_file to understand the code first.
2. Make small, targeted changes with edit_file. Use write_file only for new files.
3. ALWAYS run the code (run_code) or the tests (run_shell) after changing something.
4. If there is an error, read it carefully, fix the cause, and run again.
5. Never edit test files unless the user asks you to.
6. When the task is done, reply with a short summary of what you changed and how you verified it.
"""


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
            system_instruction=SYSTEM_PROMPT,
            tools=[types.Tool(function_declarations=tools.DECLARATIONS)],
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

    def run(self, user_message: str) -> str:
        self.history.append(types.Content(role="user", parts=[types.Part(text=user_message)]))
        self.steps_used = 0

        for step in range(1, self.max_steps + 1):
            self.steps_used = step
            response = self.client.models.generate_content(
                model=self.model, contents=self.history, config=self.gen_config)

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