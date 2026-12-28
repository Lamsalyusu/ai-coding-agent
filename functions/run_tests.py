import os
import shlex
import subprocess
import sys
from config import MAX_CHARS
from google.genai import types
from functions.search_code import SKIP_DIRS

TEST_TIMEOUT = 60

def get_test_command(working_directory, test_cmd=None):
    # a command given with --test-cmd always wins
    if test_cmd:
        return shlex.split(test_cmd)

    # -B: don't write .pyc files (a stale .pyc can hide a same-size edit)
    if os.path.isfile(os.path.join(working_directory, "tests.py")):
        return [sys.executable, "-B", "tests.py"]

    # otherwise look for pytest-style files: test_*.py or *_test.py
    for root, dirs, files in os.walk(working_directory):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for file_name in files:
            if file_name.endswith(".py") and (file_name.startswith("test_") or file_name.endswith("_test.py")):
                return [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"]

    return None

def run_test_command(working_directory, command):
    try:
        result = subprocess.run(command, cwd=working_directory, timeout=TEST_TIMEOUT,
                                capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        return False, f"Tests timed out after {TEST_TIMEOUT} seconds"
    except FileNotFoundError as e:
        return False, f"Could not run the test command: {e}"

    output = result.stdout + result.stderr
    # keep the end of the output: that's where the failure summary is
    if len(output) > MAX_CHARS:
        output = f"[...test output cut, showing the last {MAX_CHARS} characters]\n" + output[-MAX_CHARS:]
    return result.returncode == 0, output

def run_tests(working_directory, test_cmd=None):
    command = get_test_command(working_directory, test_cmd)
    if command is None:
        return "No tests found in this project."

    passed, output = run_test_command(working_directory, command)
    return f"Tests {'PASSED' if passed else 'FAILED'}\n{output}"

# no parameters: the model can run the tests, but can't choose what command runs
schema_run_tests = types.FunctionDeclaration(
    name="run_tests",
    description="Runs the project's tests and returns PASSED or FAILED with the test output. Use it before changing code to see what is broken, and after a fix to check it works.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={},
    ),
)
