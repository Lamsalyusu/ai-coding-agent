import os
import subprocess
from config import MAX_CHARS
from google.genai import types

PROTECTED_BRANCHES = {"main", "master"}

def is_git_repo(working_directory):
    # only the repo's own root folder counts, so the agent can never
    # commit to a parent repo (e.g. a benchmark folder inside this project)
    return os.path.isdir(os.path.join(working_directory, ".git"))

def _git(working_directory, *args):
    result = subprocess.run(["git", *args], cwd=working_directory, timeout=60,
                            capture_output=True, text=True)
    return result.returncode, (result.stdout + result.stderr).strip()

def _check_branch_name(working_directory, branch):
    if branch in PROTECTED_BRANCHES:
        return f'Error: not allowed to use "{branch}", pick a new branch name like "fix/short-description"'
    code, _ = _git(working_directory, "check-ref-format", "--branch", branch)
    if code != 0 or branch.startswith("-"):
        return f'Error: "{branch}" is not a valid branch name'
    return None

def git_diff(working_directory):
    _, status = _git(working_directory, "status", "--short", "--branch")
    _, diff = _git(working_directory, "diff")
    if len(diff) > MAX_CHARS:
        diff = diff[:MAX_CHARS] + f"\n[...diff cut off at {MAX_CHARS} characters]"
    return f"STATUS:\n{status}\n\nDIFF:\n{diff or '(no changes to tracked files)'}"

def git_commit(working_directory, branch, message):
    error = _check_branch_name(working_directory, branch)
    if error:
        return error

    # switch to the branch (create it if needed); uncommitted changes come along
    code, output = _git(working_directory, "switch", branch)
    if code != 0:
        code, output = _git(working_directory, "switch", "-c", branch)
        if code != 0:
            return f"Error creating branch: {output}"

    _git(working_directory, "add", "-A")
    code, output = _git(working_directory, "commit", "-m", message)
    if code != 0:
        return f"Error committing: {output}"
    return f'Committed to branch "{branch}":\n{output}'

def git_push(working_directory, branch):
    error = _check_branch_name(working_directory, branch)
    if error:
        return error
    code, output = _git(working_directory, "push", "-u", "origin", branch)
    if code != 0:
        return f"Error pushing: {output}"
    return f'Pushed branch "{branch}" to origin:\n{output}'

schema_git_diff = types.FunctionDeclaration(
    name="git_diff",
    description="Shows the current git branch, which files changed, and the diff of uncommitted changes. Use it to review your changes before committing.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={},
    ),
)

schema_git_commit = types.FunctionDeclaration(
    name="git_commit",
    description="Switches to a branch (creating it if needed, never main/master) and commits all current changes on it.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "branch": types.Schema(
                type=types.Type.STRING,
                description='Branch name, e.g. "fix/divide-by-zero".',
            ),
            "message": types.Schema(
                type=types.Type.STRING,
                description="A short commit message describing the change.",
            ),
        },
        required=["branch", "message"],
    ),
)

schema_git_push = types.FunctionDeclaration(
    name="git_push",
    description="Pushes a branch to the origin remote (e.g. GitHub). Never pushes main/master.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "branch": types.Schema(
                type=types.Type.STRING,
                description="The branch to push.",
            ),
        },
        required=["branch"],
    ),
)
