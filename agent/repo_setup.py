import os
import re
import subprocess

WORKSPACE = "workspace"

def _git(cwd, *args):
    result = subprocess.run(["git", *args], cwd=cwd, timeout=300, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {(result.stdout + result.stderr).strip()}")
    return result.stdout.strip()

def prepare_repo(repo):
    """Clones owner/name into workspace/<name>, or updates it if it's already there.

    Returns (folder, default_branch). The agent always starts from the latest
    default branch, so each fix begins from what's on GitHub right now.
    """
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(f'--repo must look like "owner/name", got "{repo}"')

    name = repo.split("/")[1]
    folder = os.path.join(WORKSPACE, name)

    if not os.path.isdir(os.path.join(folder, ".git")):
        print(f" -Cloning {repo} into {folder}")
        os.makedirs(WORKSPACE, exist_ok=True)
        _git(".", "clone", f"https://github.com/{repo}.git", folder)
    else:
        if _git(folder, "status", "--porcelain"):
            raise RuntimeError(f"{folder} has uncommitted changes; commit or discard them first")
        print(f" -Updating {folder}")
        _git(folder, "fetch", "origin")

    # e.g. "origin/main" -> "main"
    default_branch = _git(folder, "rev-parse", "--abbrev-ref", "origin/HEAD").split("/", 1)[1]
    _git(folder, "switch", default_branch)
    _git(folder, "pull", "--ff-only", "origin", default_branch)
    return folder, default_branch
