import os
import argparse
from dotenv import load_dotenv
from google import genai
import sys
from google.genai import types
from functions.get_files_info import get_files_info
from functions.get_files_info import schema_get_file_info
from functions.get_file_contents import schema_get_file_content
from functions.run_python_file import schema_run_python_file
from functions.write_files import schema_write_file
from functions.edit_file import schema_edit_file
from functions.search_code import schema_search_code
from call_function import call_function
from google.genai import errors
from functions.search_code import search_code
import time
import subprocess

def generate_with_retry(client, messages, config, max_retries=5):
    for attempt in range(max_retries):
        try:
            return client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=messages,
                config=config
            )
        except errors.ClientError as e:
            if e.code != 429 or attempt == max_retries - 1:
                raise
            delay = 15
            for detail in (e.details or {}).get("error", {}).get("details", []):
                if detail.get("@type", "").endswith("RetryInfo"):
                    delay = float(detail["retryDelay"].rstrip("s")) + 1
            print(f" -Rate limited, waiting {delay:.0f}s before retrying...")
            time.sleep(delay)

def run_tests(working_dir):
    result = subprocess.run(['python',"tests.py"],cwd = working_dir,timeout=30,capture_output=True,text=True)
    passed = result.returncode == 0
    output = result.stdout + result.stderr
    return passed,output


def main():
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    client = genai.Client(api_key=api_key)

    system_prompt = """
    You are a helpful AI coding agent.

    when a user asks for a question or makes a request , make a function call plan. You can perform following operations:

    -List files and directories
    -Read the contents of a file 
    -Write to a file
    -Edit part of a file
    -Run a pythin file with optional arguments


    ALl paths you provide should be relative to the working directory.YOu do not need to specify the working directory in your function call.

    When asked to fix a bug: explore the code, run it to reproduce the problem, then save the fix.
    Prefer edit_file for small changes; use write_file only for new files or full rewrites
    (write_file needs the complete file contents). Run the code again to confirm the fix works.
    Do not keep re-reading or re-running files without making progress. When you are done, reply with a short
    summary of what was wrong and what you changed.

    Your work is checked by running tests.py when you finish. If tests fail, you will see the output and must fix it.

    """

    parser = argparse.ArgumentParser()
    parser.add_argument("prompt")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--dir", default="calculator")
    args = parser.parse_args()

    prompt = args.prompt
    verbose_flag = args.verbose
    working_dir = args.dir

    messages = [
        types.Content(
            role="user",
            parts=[types.Part(text=prompt)]
        )
    ]

    available_functions = types.Tool(
        function_declarations=[
            schema_get_file_info,
            schema_get_file_content,
            schema_run_python_file,
            schema_write_file,
            schema_edit_file,
            schema_search_code
        ]
    )

    config = types.GenerateContentConfig(
        tools=[available_functions],
        system_instruction= system_prompt
    )

    max_iters = 20
    test_failures=0
    for i in range(0,max_iters):

        response = generate_with_retry(client, messages, config)

        if response is None or response.usage_metadata is None:
            print("response is malformed")
            return 
        if verbose_flag:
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
                result = call_function(function_call_part,working_dir,verbose_flag)
                messages.append(result)
        else:
            passed,output = run_tests(working_dir)

            if passed:
                print(response.text)
                print("Test passed")
                return 

            test_failures += 1
            if test_failures >= 3:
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

main()