import os
import argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from agent.agent_loop import run_agent

def main():
    parser = argparse.ArgumentParser(description="AI coding agent that fixes bugs and checks its fixes with tests")
    parser.add_argument("prompt")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--dir", default="calculator", help="folder the agent works in")
    parser.add_argument("--test-cmd", help='command that runs the tests, e.g. "pytest -q" (default: auto-detect)')
    parser.add_argument("--allow-push", action="store_true", help="let the agent push branches to the git remote")
    args = parser.parse_args()

    load_dotenv()
    # timeout is in milliseconds: a stuck request fails after 2 minutes instead of hanging forever
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"),
                          http_options=types.HttpOptions(timeout=120_000))

    run_agent(client, args.prompt, args.dir, args.verbose, args.test_cmd, args.allow_push)

if __name__ == "__main__":
    main()
