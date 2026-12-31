import os
import argparse
from dotenv import load_dotenv
from agent.agent_loop import run_agent
from agent.repo_setup import prepare_repo, checkout_pr
from config import PROVIDER, GEMINI_MODEL, NVIDIA_MODEL, MAX_ITERS, DEFAULT_REPO, REPO_SETTINGS
from agent.providers import create_client, ProviderError

def main():
    parser = argparse.ArgumentParser(description="AI coding agent that fixes bugs and checks its fixes with tests")
    parser.add_argument("prompt", nargs="?", help="what to do (optional with --issue or --merge-pr)")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--dir", default="calculator", help="folder the agent works in")
    parser.add_argument("--test-cmd", help='command that runs the tests, e.g. "pytest -q" (default: auto-detect)')
    parser.add_argument("--allow-push", action="store_true", help="let the agent push branches to the git remote")
    parser.add_argument("--repo", help=f'GitHub repo "owner/name": cloned or updated in workspace/, then used as --dir (default for --issue/--merge-pr: {DEFAULT_REPO})')
    parser.add_argument("--github", action="store_true", help="give the agent GitHub tools (issues, PRs) through MCP")
    parser.add_argument("--issue", type=int, metavar="N", help='shortcut: fix GitHub issue #N (same as "fix issue #N" --github)')
    parser.add_argument("--merge-pr", type=int, metavar="N", help="review an existing pull request #N and merge it if it's good; needs --allow-push")
    parser.add_argument("--auto-merge", action="store_true", help="let the agent review and merge its own PR (only if tests pass); needs --allow-push")
    parser.add_argument("--provider", choices=["gemini", "nvidia"], default=PROVIDER, help=f"which model API to use (default: {PROVIDER})")
    parser.add_argument("--model", help=f"model name (default: {GEMINI_MODEL} for gemini, {NVIDIA_MODEL} for nvidia)")
    parser.add_argument("--max-steps", type=int, help=f"max model calls per run (default: {MAX_ITERS})")
    args = parser.parse_args()

    # shortcuts: --issue / --merge-pr fill in the prompt and turn on the GitHub tools
    if args.issue is not None:
        args.github = True
        args.prompt = args.prompt or f"fix issue #{args.issue}"
    if args.merge_pr is not None:
        args.github = True
        args.prompt = args.prompt or f"review and merge PR #{args.merge_pr}"
    if args.github and not args.repo:
        args.repo = DEFAULT_REPO
    if not args.prompt:
        parser.error("say what to do: a prompt, --issue N or --merge-pr N")

    if args.github and not args.repo:
        parser.error("--github needs --repo owner/name, so the agent knows which repository to use")
    if args.auto_merge and not (args.github and args.allow_push):
        parser.error("--auto-merge needs --allow-push (the agent must push and open the PR first)")
    if args.merge_pr is not None and not args.allow_push:
        parser.error("--merge-pr needs --allow-push")

    # per-repo defaults from config.py, unless given on the command line
    settings = REPO_SETTINGS.get(args.repo, {})
    args.test_cmd = args.test_cmd or settings.get("test_cmd")
    args.max_steps = args.max_steps or settings.get("max_steps", MAX_ITERS)

    default_branch = "main"
    if args.repo:
        args.dir, default_branch = prepare_repo(args.repo)
        if args.merge_pr is not None:
            checkout_pr(args.dir, args.merge_pr)

    load_dotenv()
    try:
        client = create_client(args.provider)
    except ProviderError as e:
        parser.error(str(e))

    run_agent(client, args.prompt, args.dir, args.verbose, args.test_cmd, args.allow_push,
              repo=args.repo if args.github else None, default_branch=default_branch,
              provider=args.provider, model=args.model, max_steps=args.max_steps,
              auto_merge=args.auto_merge, merge_pr=args.merge_pr)

if __name__ == "__main__":
    main()
