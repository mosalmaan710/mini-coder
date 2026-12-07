from google import genai

client = genai.Client()          # keep the connection in a variable
for m in client.models.list():
    if "flash" in m.name:
        print(m.name)