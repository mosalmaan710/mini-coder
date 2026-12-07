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