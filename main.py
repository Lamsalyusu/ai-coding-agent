import os
import argparse
from dotenv import load_dotenv
from agent.agent_loop import run_agent
from agent.repo_setup import prepare_repo
from config import PROVIDER, GEMINI_MODEL, NVIDIA_MODEL, MAX_ITERS
from agent.providers import create_client, ProviderError

def main():
    parser = argparse.ArgumentParser(description="AI coding agent that fixes bugs and checks its fixes with tests")
    parser.add_argument("prompt")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--dir", default="calculator", help="folder the agent works in")
    parser.add_argument("--test-cmd", help='command that runs the tests, e.g. "pytest -q" (default: auto-detect)')
    parser.add_argument("--allow-push", action="store_true", help="let the agent push branches to the git remote")
    parser.add_argument("--repo", help='GitHub repo "owner/name": cloned or updated in workspace/, then used as --dir')
    parser.add_argument("--github", action="store_true", help="give the agent GitHub tools (issues, PRs) through MCP; needs --repo")
    parser.add_argument("--auto-merge", action="store_true", help="let the agent review and merge its own PR (only if tests pass); needs --github and --allow-push")
    parser.add_argument("--provider", choices=["gemini", "nvidia"], default=PROVIDER, help=f"which model API to use (default: {PROVIDER})")
    parser.add_argument("--model", help=f"model name (default: {GEMINI_MODEL} for gemini, {NVIDIA_MODEL} for nvidia)")
    parser.add_argument("--max-steps", type=int, default=MAX_ITERS, help=f"max model calls per run (default: {MAX_ITERS})")
    args = parser.parse_args()

    if args.github and not args.repo:
        parser.error("--github needs --repo owner/name, so the agent knows which repository to use")
    if args.auto_merge and not (args.github and args.allow_push):
        parser.error("--auto-merge needs --github and --allow-push (the agent must push and open the PR first)")

    default_branch = "main"
    if args.repo:
        args.dir, default_branch = prepare_repo(args.repo)

    load_dotenv()
    try:
        client = create_client(args.provider)
    except ProviderError as e:
        parser.error(str(e))

    run_agent(client, args.prompt, args.dir, args.verbose, args.test_cmd, args.allow_push,
              repo=args.repo if args.github else None, default_branch=default_branch,
              provider=args.provider, model=args.model, max_steps=args.max_steps,
              auto_merge=args.auto_merge)

if __name__ == "__main__":
    main()
