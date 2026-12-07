import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()
MODEL = os.getenv("MODEL")       # reads gemini-3.5-flash-lite from .env

# The question: typed after the command, or a default
QUESTION = sys.argv[1] if len(sys.argv) > 1 else "What does hello.py do?"

# ---- 1. The tool: a normal Python function ----
def read_file(path: str) -> str:
    with open(path) as f:
        return f.read()

# ---- 2. The tool's description: this is all the AI sees ----
read_file_decl = {
    "name": "read_file",
    "description": "Read a text file from disk and return its contents.",
    "parameters_json_schema": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path of the file"}
        },
        "required": ["path"],
    },
}
config = types.GenerateContentConfig(
    tools=[types.Tool(function_declarations=[read_file_decl])]
)

# ---- 3. Ask the question ----
contents = [types.Content(role="user", parts=[types.Part(text=QUESTION)])]
r = client.models.generate_content(model=MODEL, contents=contents, config=config)

if not r.function_calls:
    print("AI answered WITHOUT using a tool:", r.text)
else:
    call = r.function_calls[0]
    print("STEP 1 - AI asks for:", call.name, dict(call.args))

    # ---- 4. WE run the tool (not the AI) ----
    result = read_file(**call.args)
    print("STEP 2 - our code ran it and got:", repr(result))

    # ---- 5. Send the AI its own request + our result ----
    contents.append(r.candidates[0].content)
    contents.append(types.Content(role="user", parts=[
        types.Part.from_function_response(
            name=call.name, response={"result": result}, id=call.id)
    ]))

    # ---- 6. Ask again: now it can answer ----
    r2 = client.models.generate_content(model=MODEL, contents=contents, config=config)
    print("STEP 3 - final answer:", r2.text)