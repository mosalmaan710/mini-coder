"""Terminal chat with the agent.  Run:  python -m minicoder.cli"""
from google import genai
from minicoder import config, sandbox
from minicoder.agent import Agent


def main() -> None:
    config.WORKSPACE.mkdir(exist_ok=True)
    sandbox.start()
    client = genai.Client()   # reads GEMINI_API_KEY from the environment
    agent = Agent(client)
    print(f"mini-coder | model={config.MODEL} | sandbox={config.SANDBOX} | workspace={config.WORKSPACE}")
    print("Type a task. Commands: /reset  /exit\n")
    try:
        while True:
            try:
                msg = input("you> ").strip()
            except EOFError:
                break
            if not msg:
                continue
            if msg == "/exit":
                break
            if msg == "/reset":
                agent.reset()
                print("(history cleared)")
                continue
            try:
                reply = agent.run(msg)
            except KeyboardInterrupt:
                print("\n(interrupted)")
                continue
            except Exception as e:      # API errors, rate limits, network
                print(f"API error: {e}")
                continue
            print(f"\nagent> {reply}  [{agent.steps_used} steps]\n")
    finally:
        sandbox.stop()


if __name__ == "__main__":
    main()