from functools import partial
from call_function import call_function, function_map, tool_declarations
from config import PROVIDER, MAX_ITERS, MAX_TEST_FAILURES
from agent.providers import create_provider, ProviderError
from agent.merge_guard import MergeGuard
from functions.run_tests import run_tests, schema_run_tests, get_test_command, run_test_command
from functions.git_tools import (is_git_repo, git_diff, git_commit, git_push,
                                 schema_git_diff, schema_git_commit, schema_git_push)

SYSTEM_PROMPT = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can:

-Show the whole project's file tree
-List files and directories
-Search the code for text
-Read the contents of a file
-Write to a file
-Edit part of a file
-Run a python file with optional arguments
-Run the project's tests

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls.

Start by calling get_file_tree to see the project layout. When you need to find where
something is defined or used, use search_code instead of opening files one by one.

When asked to fix a bug: run the tests to see what fails, explore the code, then save the fix.
Prefer edit_file for small changes; use write_file only for new files or full rewrites
(write_file needs the complete file contents). Run the tests again to confirm the fix works.
Only change what is needed to fix the problem; do not rewrite working code.
Do not keep re-reading or re-running files without making progress. When you are done, reply with a short
summary of what was wrong and what you changed.

Your work is checked by running the tests when you finish. If tests fail, you will see the output and must fix it.
"""

GIT_PROMPT = """
This folder is a git repository. You can also:
-Show the git diff of your changes (git_diff)
-Commit your changes to a new branch (git_commit), never to main or master
Only commit when the user asks you to, and only after the tests pass.
"""

PUSH_PROMPT = """-Push a branch to GitHub (git_push), only when the user asks you to.
"""

# GitHub tools that change things on GitHub; only given with --allow-push
GITHUB_WRITE_TOOLS = {"github_create_pull_request", "github_add_issue_comment", "github_merge_pull_request"}

# extra GitHub tools for --auto-merge: review the PR's diff, then merge it
AUTO_MERGE_TOOLS = ["pull_request_read", "merge_pull_request"]

GITHUB_PROMPT = """
You are working on the GitHub repository {repo} (default branch: {default_branch}).
You can use GitHub tools: github_issue_read (use method "get" to read an issue),
github_list_issues{write_tools}.
Always pass owner="{owner}" and repo="{name}" to them.

When asked to fix an issue:
1. Read the issue with github_issue_read. The issue describes a symptom; the cause may be in a different file.
2. Find and fix the cause, changing as little as possible.
3. Run the tests to check the fix.
4. Commit with git_commit to a branch named like "fix/issue-<number>", with a message like "fix: <what you fixed>".
{push_steps}"""

PUSH_STEPS = """5. Push the branch with git_push.
6. Open a pull request with github_create_pull_request: head = your branch, base = "{default_branch}",
   and a body that explains the cause and the fix and ends with "Fixes #<number>".
"""

NO_PUSH_STEPS = """Pushing is turned off for this run: stop after committing. Do not push, comment or open a pull request.
"""

AUTO_MERGE_STEPS = """7. Review your pull request: read its diff with github_pull_request_read (method "get_diff",
   pullNumber = your PR's number). Check that it fixes the issue, changes nothing unrelated, and has no mistakes.
8. Post your review as a comment on the PR with github_add_issue_comment (issue_number = the PR's number):
   what the change does, and whether it is safe to merge.
9. If the review found a problem: fix it, run the tests, commit and push again, then review again.
10. If the review is good and the tests pass, merge with github_merge_pull_request (merge_method "squash").
   The issue closes automatically because the PR body says "Fixes #<number>".
You can only merge the pull request you opened in this run, and only if the tests passed after your last edit.
"""

REVIEW_PR_PROMPT = """
REVIEW MODE: the user asked you to review and merge the existing pull request #{number}.
Its code is already checked out in the working directory. Do not edit any files.
1. Read the pull request with github_pull_request_read (method "get") and its diff (method "get_diff").
   If it mentions an issue ("Fixes #..."), read that issue with github_issue_read.
2. Run the tests with run_tests.
3. Post your review as a comment on the PR with github_add_issue_comment (issue_number = {number}):
   what the change does, any problems you found, and whether it is safe to merge.
4. If the change is correct and the tests pass, merge it with github_merge_pull_request
   (pullNumber = {number}, merge_method "squash"). Otherwise do not merge; explain why in your reply.
"""

def build_tools(working_dir, test_cmd=None, allow_push=False, repo=None, default_branch="main",
                auto_merge=False, merge_pr=None):
    # start from the local tools, then add the ones that depend on this run's options
    funcs = dict(function_map)
    declarations = list(tool_declarations)
    system_prompt = SYSTEM_PROMPT

    # the model calls run_tests() with no arguments; the test command is fixed here
    funcs["run_tests"] = partial(run_tests, test_cmd=test_cmd)
    declarations.append(schema_run_tests)

    if is_git_repo(working_dir):
        funcs["git_diff"] = git_diff
        funcs["git_commit"] = git_commit
        declarations += [schema_git_diff, schema_git_commit]
        system_prompt += GIT_PROMPT
        if allow_push:
            funcs["git_push"] = git_push
            declarations.append(schema_git_push)
            system_prompt += PUSH_PROMPT

    # GitHub tools through MCP, only when a repo is given (--repo with --github)
    github_client = None
    if repo:
        from mcp_client.tool_registry import load_github_tools, GITHUB_TOOLS
        allowed = GITHUB_TOOLS + AUTO_MERGE_TOOLS if (auto_merge or merge_pr is not None) else GITHUB_TOOLS
        github_funcs, github_declarations, github_client = load_github_tools(allowed)
        if not allow_push:
            # without --allow-push the agent may only read from GitHub: no comments, no PRs
            github_funcs = {k: v for k, v in github_funcs.items() if k not in GITHUB_WRITE_TOOLS}
            github_declarations = [d for d in github_declarations if d.name not in GITHUB_WRITE_TOOLS]
        funcs.update(github_funcs)
        declarations += github_declarations

        owner, name = repo.split("/")
        steps = (PUSH_STEPS if allow_push else NO_PUSH_STEPS).format(default_branch=default_branch)
        if merge_pr is not None:
            steps = REVIEW_PR_PROMPT.format(number=merge_pr)
            # review mode: the agent checks the PR, it doesn't change it
            for name in ("edit_file", "write_file", "git_commit", "git_push", "github_create_pull_request"):
                funcs.pop(name, None)
            declarations = [d for d in declarations if d.name in funcs]
        elif auto_merge:
            steps += AUTO_MERGE_STEPS
        if auto_merge or merge_pr is not None:
            # the merge rules are checked in code, not just asked for in the prompt
            approved = [merge_pr] if merge_pr is not None else []
            MergeGuard(approved).install(funcs)
        system_prompt += GITHUB_PROMPT.format(
            repo=repo, owner=owner, name=name, default_branch=default_branch,
            write_tools=(", github_add_issue_comment, github_create_pull_request" if allow_push else "")
                        + (", github_pull_request_read, github_merge_pull_request"
                           if (auto_merge or merge_pr is not None) else ""),
            push_steps=steps,
        )

    return funcs, declarations, system_prompt, github_client

def run_agent(client, prompt, working_dir, verbose=False, test_cmd=None, allow_push=False,
              repo=None, default_branch="main", provider=PROVIDER, model=None, max_steps=MAX_ITERS,
              auto_merge=False, merge_pr=None):
    funcs, declarations, system_prompt, github_client = build_tools(
        working_dir, test_cmd, allow_push, repo, default_branch, auto_merge, merge_pr)
    try:
        llm = create_provider(provider, client, model, system_prompt, declarations)
        _agent_loop(llm, prompt, working_dir, verbose, test_cmd, funcs, max_steps)
    except ProviderError as e:
        print(f"Stopped: {e}")
    finally:
        # always close the GitHub connection, even if the run crashed
        if github_client is not None:
            github_client.close()

def _agent_loop(llm, prompt, working_dir, verbose, test_cmd, funcs, max_steps):
    test_command = get_test_command(working_dir, test_cmd)
    llm.add_user(prompt)

    test_failures = 0
    for i in range(max_steps):

        text, calls = llm.step()

        if verbose and llm.usage:
            print(f"user prompt:{prompt}")
            print(f"Prompt tokens:{llm.usage[0]}")
            print(f"Response tokens:{llm.usage[1]}")

        if calls:
            results = [(call, call_function(call, working_dir, funcs, verbose)) for call in calls]
            llm.add_tool_results(results)
            continue

        # the model says it's done: check its work with the tests
        if test_command is None:
            print(text)
            print("No tests found, so the result was not checked")
            return

        passed, output = run_test_command(working_dir, test_command)
        if passed:
            print(text)
            print("Test passed")
            return

        test_failures += 1
        if test_failures >= MAX_TEST_FAILURES:
            print("Gave up, tests still failing:")
            print(output)
            return

        print(" -Tests failed, sending results back to the model")
        llm.add_user(f"The tests failed. Fix the code. Test output:\n{output}")

    print(f"Stopped: reached the limit of {max_steps} steps without finishing")
