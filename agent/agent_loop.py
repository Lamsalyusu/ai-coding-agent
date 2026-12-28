import time
import httpx2  # the HTTP library google-genai uses
from functools import partial
from google.genai import errors, types
from call_function import call_function, function_map, tool_declarations
from config import MODEL, MAX_ITERS, MAX_TEST_FAILURES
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

def generate_with_retry(client, messages, config, max_retries=5):
    for attempt in range(max_retries):
        try:
            return client.models.generate_content(
                model=MODEL,
                contents=messages,
                config=config
            )
        except (errors.ServerError, httpx2.TimeoutException) as e:
            # 503 "high demand", other server errors and timeouts are usually temporary
            if attempt == max_retries - 1:
                raise
            delay = 10 * (attempt + 1)
            print(f" -{type(e).__name__}, waiting {delay}s before retrying...")
            time.sleep(delay)
        except errors.ClientError as e:
            if e.code != 429 or attempt == max_retries - 1:
                raise
            delay = 15
            for detail in (e.details or {}).get("error", {}).get("details", []):
                if detail.get("@type", "").endswith("RetryInfo"):
                    delay = float(detail["retryDelay"].rstrip("s")) + 1
            print(f" -Rate limited, waiting {delay:.0f}s before retrying...")
            time.sleep(delay)

def build_tools(working_dir, test_cmd=None, allow_push=False):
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

    return funcs, declarations, system_prompt

def run_agent(client, prompt, working_dir, verbose=False, test_cmd=None, allow_push=False):
    funcs, declarations, system_prompt = build_tools(working_dir, test_cmd, allow_push)
    test_command = get_test_command(working_dir, test_cmd)

    messages = [
        types.Content(
            role="user",
            parts=[types.Part(text=prompt)]
        )
    ]

    config = types.GenerateContentConfig(
        tools=[types.Tool(function_declarations=declarations)],
        system_instruction=system_prompt
    )

    test_failures = 0
    for i in range(MAX_ITERS):

        response = generate_with_retry(client, messages, config)

        if response is None or response.usage_metadata is None:
            print("response is malformed")
            return
        if verbose:
            print(f"user prompt:{prompt}")
            print(f"Prompt tokens:{response.usage_metadata.prompt_token_count}")
            print(f"Response tokens:{response.usage_metadata.candidates_token_count}")

        if response.candidates:
            for candidate in response.candidates:
                if candidate is None or candidate.content is None:
                    continue
                messages.append(candidate.content)

        if response.function_calls:
            for function_call_part in response.function_calls:
                result = call_function(function_call_part, working_dir, funcs, verbose)
                messages.append(result)
            continue

        # the model says it's done: check its work with the tests
        if test_command is None:
            print(response.text)
            print("No tests found, so the result was not checked")
            return

        passed, output = run_test_command(working_dir, test_command)
        if passed:
            print(response.text)
            print("Test passed")
            return

        test_failures += 1
        if test_failures >= MAX_TEST_FAILURES:
            print("Gave up, tests still failing:")
            print(output)
            return

        print(" -Tests failed, sending results back to the model")
        messages.append(
            types.Content(
                role="user",
                parts=[types.Part(text=f"The tests failed. Fix the code. Test output:\n{output}")]
            )
        )

    print(f"Stopped: reached the limit of {MAX_ITERS} steps without finishing")
