from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()                       # read settings from .env
client = genai.Client()             # connects to Gemini using GEMINI_API_KEY
MODEL = "gemini-3.5-flash-lite"

# 1) A plain question
r = client.models.generate_content(model=MODEL, contents="Explain recursion in one sentence.")
print("1)", r.text)

# 2) A system instruction changes the AI's behaviour
cfg = types.GenerateContentConfig(system_instruction="You are a pirate. Answer in one short sentence.")
r = client.models.generate_content(model=MODEL, contents="What is a for loop?", config=cfg)
print("2)", r.text)

# 3) How many tokens did that use?
u = r.usage_metadata
print("3) tokens in:", u.prompt_token_count, "| tokens out:", u.candidates_token_count)

# 4a) Proof the model has no memory: two separate requests
client.models.generate_content(model=MODEL, contents="My name is Salmaan.")
r = client.models.generate_content(model=MODEL, contents="What is my name?")
print("4a) without history:", r.text)

# 4b) Now send the whole conversation as history
history = [
    types.Content(role="user",  parts=[types.Part(text="My name is Salmaan.")]),
    types.Content(role="model", parts=[types.Part(text="Nice to meet you, Salmaan!")]),
    types.Content(role="user",  parts=[types.Part(text="What is my name?")]),
]
r = client.models.generate_content(model=MODEL, contents=history)
print("4b) with history:", r.text)