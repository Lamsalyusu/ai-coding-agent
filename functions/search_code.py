import os
from google.genai import types

SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules"}
MAX_RESULTS = 50

def search_code(working_directory, pattern, directory="."):
    abs_working_dir = os.path.abspath(working_directory)
    abs_search_dir = os.path.abspath(os.path.join(working_directory, directory))
    if not abs_search_dir.startswith(abs_working_dir):
        return f'Error: "{directory}" is not within the working dir'
    if not os.path.isdir(abs_search_dir):
        return f'Error: "{directory}" is not a directory'

    results = []
    for root, dirs, files in os.walk(abs_search_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for file_name in files:
            file_path = os.path.join(root, file_name)
            rel_path = os.path.relpath(file_path, abs_working_dir)
            try:
                with open(file_path, "r") as f:
                    for line_number, line in enumerate(f, start=1):
                        if pattern in line:
                            results.append(f"{rel_path}:{line_number}: {line.strip()}")
                            if len(results) >= MAX_RESULTS:
                                results.append(f"[...results cut off at {MAX_RESULTS} matches]")
                                return "\n".join(results)
            except UnicodeDecodeError:
                continue

    if not results:
        return f'No matches for "{pattern}"'
    return "\n".join(results)

schema_search_code = types.FunctionDeclaration(
    name="search_code",
    description="Searches all files for a piece of text and returns every matching line as path:line_number: line. Use it to find where a function, variable or error message appears.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "pattern": types.Schema(
                type=types.Type.STRING,
                description="The text to search for (exact, case-sensitive).",
            ),
            "directory": types.Schema(
                type=types.Type.STRING,
                description="Directory to search in, relative to the working directory. Defaults to the whole working directory.",
            ),
        },
        required=["pattern"],
    ),
)
