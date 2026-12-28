import os
from google.genai import types
from functions.search_code import SKIP_DIRS   # reuse the same skip list

MAX_ENTRIES = 200

def get_file_tree(working_directory, directory="."):
    abs_working_dir = os.path.abspath(working_directory)
    abs_dir = os.path.abspath(os.path.join(working_directory, directory))
    if not abs_dir.startswith(abs_working_dir):
        return f'Error: "{directory}" is not within the working dir'
    if not os.path.isdir(abs_dir):
        return f'Error: "{directory}" is not a directory'

    lines = []
    for root, dirs, files in os.walk(abs_dir):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        rel = os.path.relpath(root, abs_dir)
        if rel == ".":
            depth = 0
        else:
            depth = rel.count(os.sep) + 1

        if depth > 0:
            lines.append("  " * (depth - 1) + os.path.basename(root) + "/")

        for file_name in sorted(files):
            lines.append("  " * depth + file_name)

        if len(lines) > MAX_ENTRIES:
            lines = lines[:MAX_ENTRIES]
            lines.append(f"[...tree cut off at {MAX_ENTRIES} entries]")
            break

    if not lines:
        return f'"{directory}" is empty'
    return "\n".join(lines)

schema_get_file_tree = types.FunctionDeclaration(
    name="get_file_tree",
    description="Shows all files and folders (including subfolders) as an indented tree. Use this first to understand a project's layout.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="Directory to show, relative to the working directory. Defaults to the whole working directory.",
            ),
        },
    ),
)
