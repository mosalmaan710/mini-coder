"""The agent's tools: plain Python functions + a description the LLM can read."""
import shlex
from pathlib import Path
from minicoder import config, sandbox

MAX_OUTPUT = 8000  # characters; long outputs waste the context window


def safe_path(path: str) -> Path:
    """Turn a relative path into an absolute one INSIDE the workspace, or refuse."""
    p = (config.WORKSPACE / path).resolve()
    if not p.is_relative_to(config.WORKSPACE):
        raise ValueError(f"Path '{path}' is outside the workspace")
    return p


def truncate(text: str) -> str:
    if len(text) <= MAX_OUTPUT:
        return text
    half = MAX_OUTPUT // 2
    return text[:half] + f"\n... [{len(text) - MAX_OUTPUT} chars cut] ...\n" + text[-half:]


def list_files(path: str = ".") -> str:
    root = safe_path(path)
    files = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(config.WORKSPACE)
        if p.is_file() and not any(part.startswith(".") for part in rel.parts) \
                and p.suffix not in (".class", ".o"):
            files.append(str(rel))
    return "\n".join(files) or "(no files)"


def read_file(path: str) -> str:
    p = safe_path(path)
    if not p.is_file():
        return f"Error: {path} does not exist"
    lines = p.read_text().splitlines()
    return truncate("\n".join(f"{i + 1:4}| {line}" for i, line in enumerate(lines)))


def write_file(path: str, content: str) -> str:
    p = safe_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return f"Wrote {len(content.splitlines())} lines to {path}"

def edit_file(path: str, old_text: str, new_text: str) -> str:
    p = safe_path(path)
    if not p.is_file():
        return f"Error: {path} does not exist"
    text = p.read_text()
    count = text.count(old_text)
    if count == 0:
        return "Error: old_text not found. Read the file again and copy the text exactly (without line numbers)."
    if count > 1:
        return f"Error: old_text appears {count} times. Include more surrounding lines so it is unique."
    p.write_text(text.replace(old_text, new_text, 1))
    return f"Edited {path}"


def run_shell(command: str) -> str:
    code, out, err = sandbox.run(command)
    return truncate(f"exit code: {code}\nstdout:\n{out}\nstderr:\n{err}")


# -------- registry: name -> function, and the schemas the LLM sees --------

def run_code(path: str, stdin: str = "") -> str:
    """Compile (if needed) and run a Python, C or Java file."""
    p = safe_path(path)
    if not p.is_file():
        return f"Error: {path} does not exist"
    f = shlex.quote(path)
    ext = p.suffix.lower()
    if ext == ".py":
        cmd = f"python3 {f}"
    elif ext == ".c":
        cmd = f"mkdir -p .build && gcc -Wall {f} -o .build/prog -lm && ./.build/prog"
    elif ext == ".cpp":
        cmd = f"mkdir -p .build && g++ -Wall {f} -o .build/prog && ./.build/prog"
    elif ext == ".java":
        cls = shlex.quote(p.stem)  # Java: class name must match file name
        cmd = f"mkdir -p .build && javac -d .build {f} && java -cp .build {cls}"
    else:
        return f"Error: don't know how to run '{ext}' files. Use run_shell instead."
    code, out, err = sandbox.run(cmd, stdin=stdin or None)
    return truncate(f"exit code: {code}\ncommand: {cmd}\nstdout:\n{out}\nstderr:\n{err}")

TOOLS = {f.__name__: f for f in
         [list_files, read_file, write_file, edit_file,run_shell, run_code]}

NEEDS_APPROVAL = {"run_shell"}


def _s(desc):  # small helper for a string parameter
    return {"type": "string", "description": desc}


DECLARATIONS = [
    {"name": "list_files",
     "description": "List all files in the workspace (or in a sub-folder).",
     "parameters_json_schema": {"type": "object", "properties": {
         "path": _s("Folder relative to the workspace. Default '.'")}}},
    {"name": "read_file",
     "description": "Read a file. Output has line numbers like '  12| code'; "
                    "the numbers are NOT part of the file.",
     "parameters_json_schema": {"type": "object", "properties": {
         "path": _s("File path relative to the workspace")}, "required": ["path"]}},
    {"name": "write_file",
     "description": "Create a new file or completely overwrite one. "
                    "For small changes to existing files prefer edit_file.",
     "parameters_json_schema": {"type": "object", "properties": {
         "path": _s("File path relative to the workspace"),
         "content": _s("The full file content")}, "required": ["path", "content"]}},
    {"name": "edit_file",
     "description": "Replace one exact occurrence of old_text with new_text in a file. "
                    "old_text must match the file exactly and be unique.",
     "parameters_json_schema": {"type": "object", "properties": {
         "path": _s("File path relative to the workspace"),
         "old_text": _s("Exact text to find (copied from the file, no line numbers)"),
         "new_text": _s("Replacement text")}, "required": ["path", "old_text", "new_text"]}},
    {"name": "run_shell",
     "description": "Run a bash command in the workspace (e.g. ls, grep, running tests). "
                    "30 second timeout. No internet.",
     "parameters_json_schema": {"type": "object", "properties": {
         "command": _s("The bash command")}, "required": ["command"]}},
    {"name": "run_code",
     "description": "Compile if needed and run a .py, .c, .cpp or .java file. Returns "
                    "exit code, stdout and stderr (compiler errors appear in stderr).",
     "parameters_json_schema": {"type": "object", "properties": {
         "path": _s("Source file path relative to the workspace"),
         "stdin": _s("Optional text to send to the program's standard input")},
         "required": ["path"]}},
]                  