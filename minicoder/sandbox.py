"""Runs shell commands either on your machine or inside a Docker container."""
import os
import subprocess

from minicoder import config


def run(command: str, timeout: int = 30, stdin: str | None = None) -> tuple[int, str, str]:
    """Run a command in the workspace. Returns (exit_code, stdout, stderr)."""
    if config.SANDBOX == "docker":
        # `timeout` runs INSIDE the container, so a stuck program really gets killed
        argv = ["docker", "exec", "-i", "-w", "/work", config.CONTAINER,
                "timeout", f"{timeout}s", "bash", "-c", command]
        cwd = None
    else:
        argv = ["bash", "-c", command]
        cwd = config.WORKSPACE
    try:
        r = subprocess.run(argv, cwd=cwd, input=stdin, capture_output=True,
                           text=True, timeout=timeout + 5)
    except subprocess.TimeoutExpired:
        return 124, "", f"Timed out after {timeout}s"
    if r.returncode == 124:
        return 124, r.stdout, r.stderr + f"\nTimed out after {timeout}s"
    return r.returncode, r.stdout, r.stderr


def start() -> None:
    """Start the sandbox container (call once when the CLI starts)."""
    if config.SANDBOX != "docker":
        return
    subprocess.run(["docker", "rm", "-f", config.CONTAINER], capture_output=True)
    subprocess.run([
        "docker", "run", "-d", "--name", config.CONTAINER,
        "--user", f"{os.getuid()}:{os.getgid()}",  # run as YOU, not root (files stay deletable)
        "--network", "none",          # no internet inside the sandbox
        "--memory", "512m", "--cpus", "1", "--pids-limit", "256",
        "-v", f"{config.WORKSPACE}:/work",
        "minicoder-sandbox", "sleep", "infinity",
    ], check=True, capture_output=True)


def stop() -> None:
    if config.SANDBOX == "docker":
        subprocess.run(["docker", "rm", "-f", config.CONTAINER], capture_output=True)