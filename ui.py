"""A small web UI for the agent, for demos: uv run streamlit run ui.py

It builds the same command you would type, shows it, runs main.py and streams
its output live. All the logic and safety rules stay in main.py and the agent.
Run it on your own computer only: it uses the API keys and GitHub token in .env.
"""
import re
import shlex
import subprocess
import sys

import streamlit as st

from config import PROVIDER, GEMINI_MODEL, NVIDIA_MODEL, DEFAULT_REPO

MODES = {
    "fix_issue": "Fix a GitHub issue",
    "merge_pr": "Review & merge a pull request",
    "local": "Fix a bug in a local folder",
}

def build_command(mode, provider, model, repo, number, prompt, folder,
                  open_pr, auto_merge, verbose):
    """Turns the form into the main.py command line (a list of arguments)."""
    cmd = ["main.py"]
    if mode == "fix_issue":
        cmd += ["--issue", str(number), "--repo", repo]
        if open_pr:
            cmd.append("--allow-push")
            if auto_merge:
                cmd.append("--auto-merge")
    elif mode == "merge_pr":
        cmd += ["--merge-pr", str(number), "--repo", repo, "--allow-push"]
    else:
        cmd += [prompt, "--dir", folder]
    cmd += ["--provider", provider]
    if model:
        cmd += ["--model", model]
    if verbose:
        cmd.append("--verbose")
    return cmd

def pull_request_links(text):
    return sorted(set(re.findall(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+", text)))


st.set_page_config(page_title="AI Coding Agent")
st.title("AI Coding Agent")
st.caption("Finds and fixes bugs, checks the fix with tests, and works with GitHub issues and pull requests.")

with st.sidebar:
    st.header("Model")
    providers = ["gemini", "nvidia"]
    provider = st.selectbox("Provider", providers, index=providers.index(PROVIDER))
    default_model = GEMINI_MODEL if provider == "gemini" else NVIDIA_MODEL
    model = st.text_input("Model", placeholder=default_model,
                          help="Leave empty to use the default model.").strip()
    verbose = st.checkbox("Show tool arguments (verbose)")

mode = st.radio("What should the agent do?", list(MODES), format_func=MODES.get, horizontal=True)

repo = number = prompt = folder = None
open_pr = auto_merge = False

if mode in ("fix_issue", "merge_pr"):
    repo = st.text_input("Repository (owner/name)", value=DEFAULT_REPO).strip()
    label = "Issue number" if mode == "fix_issue" else "Pull request number"
    number = st.number_input(label, min_value=1, step=1, value=1)
    if mode == "fix_issue":
        open_pr = st.checkbox("Push the fix and open a pull request", value=True)
        auto_merge = st.checkbox("Then review and merge the pull request (closes the issue)",
                                 disabled=not open_pr)
        if not open_pr:
            st.info("Safe mode: the agent fixes and commits locally, and only reads from GitHub.")
    else:
        st.info("Review mode: the agent can't edit code. It runs the tests on the PR, posts a review, "
                "and merges only if everything passes.")
else:
    prompt = st.text_area("What should it do?", value="There is a bug somewhere in this project. Find it and fix it.")
    folder = st.text_input("Folder", value="calculator").strip()

ready = bool(repo) if mode != "local" else bool(prompt and folder)
command = build_command(mode, provider, model, repo, number, prompt, folder, open_pr, auto_merge, verbose)

st.markdown("**Command that will run:**")
st.code("uv run " + shlex.join(command), language="bash")

if st.button("▶ Run the agent", type="primary", disabled=not ready):
    lines = []
    output = st.empty()
    with st.status("The agent is working...", expanded=True) as status:
        # -u: unbuffered, so each line shows up as soon as the agent prints it
        process = subprocess.Popen([sys.executable, "-u", *command], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in process.stdout:
            lines.append(line.rstrip())
            output.code("\n".join(lines[-200:]), language="text")
        process.wait()

        text = "\n".join(lines)
        finished = process.returncode == 0 and not any(
            s in text for s in ("Stopped:", "Gave up", "error:"))
        status.update(label="Done" if finished else "Finished with a problem (see the output)",
                      state="complete" if finished else "error", expanded=True)

    for link in pull_request_links(text):
        st.success(f"Pull request: {link}")
