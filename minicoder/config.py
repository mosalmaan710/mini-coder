"""All settings in one place. Values come from the .env file."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("MODEL", "gemini-3.5-flash-lite")
SANDBOX = os.getenv("SANDBOX", "local")          # "local" now, "docker" from Day 11
CONTAINER = "minicoder-sandbox"
WORKSPACE = Path(os.getenv("WORKSPACE", "workspace")).resolve()
MAX_STEPS = int(os.getenv("MAX_STEPS", "25"))
AUTO_APPROVE = os.getenv("AUTO_APPROVE", "0") == "1"   # used by evals in Week 3
PROMPT_STYLE = os.getenv("PROMPT", "full")   # "full" (rules 1-9) or "bare" (for the ablation test)
API_TIMEOUT = int(os.getenv("API_TIMEOUT", "90"))   # seconds to wait for Gemini before giving up