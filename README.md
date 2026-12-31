# AI Coding Agent

An AI agent in Python that finds and fixes bugs in code. It reads files, runs programs, makes targeted edits, and **checks its own fixes with automated tests** before it says it's done.

It comes with a small **benchmark** of 16 planted bugs across 3 projects, graded with hidden tests, so its performance is measured rather than assumed.

---

## How it works

You give the agent a request in plain English:

```
uv run main.py "the calculator gives wrong answers for addition, fix it"
```

The agent works in a loop:

```
1. Gemini reads your request and picks a tool  (search, read, run, test, or edit)
2. The program runs that tool
3. The result goes back to Gemini
4. Repeat until Gemini says "I'm done"
5. The program runs the tests:
     ✅ pass  →  finished
     ❌ fail  →  send the test errors to Gemini and go back to step 1
                 (gives up after 3 failed attempts)
```

### The agent's tools

| Tool | What it does |
|---|---|
| `get_file_tree` | Show every file and folder in the project as a tree |
| `get_files_info` | List files in one folder, with sizes |
| `search_code` | Find every line that contains some text (like `grep`) |
| `get_file_contents` | Read a file |
| `run_python_file` | Run a Python file (with optional arguments) |
| `run_tests` | Run the project's tests (`tests.py` or `pytest`) |
| `edit_file` | Replace one exact snippet of text in a file |
| `write_file` | Create or overwrite a whole file |
| `git_diff` | Show the current branch and uncommitted changes *(git repos only)* |
| `git_commit` | Commit all changes to a new branch, never `main`/`master` *(git repos only)* |
| `git_push` | Push a branch to the remote *(only with `--allow-push`)* |

Every file tool checks that paths stay inside the working folder, so the agent can't read or change files outside it.

---

## Key features

**1. Targeted edits (`edit_file`)**
Initially the agent could only overwrite whole files, which was error-prone and token-heavy. I added a targeted edit tool using exact-match search-and-replace with a uniqueness check, so the model must give enough context to identify the right location, and errors are returned to the model so it can self-correct.

**2. Test-driven feedback loop**
The agent doesn't get to decide on its own that it's finished. When it says "done", the program runs the project's tests. If they fail, the test output goes back to the model and it has to try again (up to 3 times).

**3. Rate-limit and outage handling**
The Gemini free tier allows 15 requests per minute. When the API says "too many requests", the agent waits the time the API suggests and retries, instead of crashing. "Server busy" errors (503) and stuck requests (2-minute timeout) are retried with increasing waits. In the benchmark, a stuck task counts as a failure instead of stopping the whole run.

**4. Works on any folder (`--dir`)**
The agent isn't tied to one project: `--dir` chooses the folder it works in.

**5. An evaluation benchmark**
See [Benchmark](#benchmark) below.

**6. Code navigation (`get_file_tree`, `search_code`)**
In a real repo the agent can't open every file one by one. It looks at the whole layout in one call, then searches for the function or error message it needs and opens only the files that match. Results are capped so a broad search can't flood the model's context.

**7. Tests as a tool, for any project**
The model can run the tests itself (before a change to see what's broken, and after it to check the fix), not only at the end. The test command is detected automatically (`tests.py`, else `pytest` if there are `test_*.py` files) or set with `--test-cmd`. The model can run the tests but can't choose the command, so it can't use this tool to run arbitrary shell commands.

**8. Git workflow with guard rails**
When the working folder is a git repository, the agent can review its diff and commit the fix to a new branch. It is never allowed to commit to `main`/`master`, and pushing is off unless you pass `--allow-push`. With `--auto-merge`, the agent also reviews its own pull request's diff, posts the review as a comment, and merges it, which closes the issue. The merge rules are enforced in code (`agent/merge_guard.py`), not only in the prompt: it can only merge the PR it opened in the same run, and only if the tests passed after its last edit. The git tools only appear when the folder is the repo's root, so the agent can't commit to a parent repository by accident.

**9. Pluggable model providers**
The agent loop doesn't depend on one model's API. Each provider (Gemini, or any OpenAI-compatible API such as NVIDIA's) translates between its own message format and the loop, so the same tools and the same benchmark run on either: `--provider nvidia` uses `nvidia/nemotron-3.5-super-vl-120b-a12b` by default.

**10. Bug fixes in the original tools**
- Arguments passed to `run_python_file` were split into single characters (`"3 + 5"` became `"3"`, `" "`, `"+"` …).
- Program output came back as raw bytes (`b'...'`) instead of text.
- A bad tool call from the model crashed the whole agent instead of being reported back to it.

---

## Benchmark

To measure the agent, I built a small exam: **16 bugs planted in 3 small projects** (a calculator, a todo list, and text utilities), from easy to hard.

For each task, the runner:

1. copies a clean, working project into a scratch folder
2. plants one bug
3. runs the agent on that folder
4. **puts the original test files back**, so the agent can't pass by editing the tests
5. grades the result with the visible tests **and a set of hidden tests**

### Why hidden tests?

Each project has two test files:

| File | Who sees it | What it checks |
|---|---|---|
| `tests.py` | the agent | basic behaviour |
| `hidden_tests.py` | grading only | edge cases |

If the agent can see every test that grades it, it can "pass" with a fix that only satisfies those tests. Hidden tests check that the fix is actually correct. **9 of the 16 bugs are caught only by the hidden tests**, so for those the agent has to find the bug by reading the code.

### Results

| Setup | Score |
|---|---|
| Visible tests only, prompt describes the symptom | 16/16 |
| Visible tests only, no hint ("there's a bug somewhere") | 16/16 |
| Hidden tests, no hint (first version) | 12/16 |
| **Hidden tests, no hint (with `get_file_tree`, `search_code` and `run_tests`)** | **13/16** |

With hidden tests and no hints:

| Bug type | First version | With navigation and test tools |
|---|---|---|
| Bugs the visible tests catch | 7/7 | 7/7 |
| Bugs only the hidden tests catch | 5/9 | 6/9 |

The latest run is one pass over all 16 tasks; one task was re-run on its own after a network error. With a single run per task, a one-task difference is within run-to-run variation, so the main result is that the new tools didn't make the agent worse. The three remaining failures (`calc_05`, `calc_07`, `todo_03`) are bugs that only the hidden tests catch.

### What I learned from the results

- **Test output was the agent's real hint.** Removing the hint from the prompt didn't change the score (16/16 both times), because the agent ran the tests and the failure messages pointed straight to the bug.
- **Without a failing test, it can get stuck.** On two tasks it ran the program 13 times without making a single edit, until it hit its 20-step limit.
- **When unsure, it rewrote working code.** On one task it rewrote the calculator's parser with a feature nobody asked for, and left the real bug in place.
- **Weak tests let wrong fixes through.** On the todo `progress()` bug, the agent used `int()` where the original used `round()`. That passes for "1 of 3 done = 33%" but gives 66% instead of 67% for "2 of 3". It even added its own test that agreed with its wrong fix. The hidden tests caught it.

---

## Getting started

### Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- A free [Gemini API key](https://aistudio.google.com/apikey)

### Setup

```bash
git clone https://github.com/Lamsalyusu/ai-coding-agent
cd coding-assistant
uv sync
```

Create a `.env` file in the project folder:

```
GEMINI_API_KEY=your_key_here
NVIDIA_API_KEY=your_key_here      # optional, for --provider nvidia (build.nvidia.com)
GITHUB_TOKEN=your_token_here      # optional, for --github (needs Issues, Pull requests, Contents: read and write)
```

### Demo UI

```bash
uv run streamlit run ui.py
```

Opens a page in your browser: pick what the agent should do (fix a GitHub issue, review and merge a pull request, or fix a bug in a local folder), fill in a number, and click **Run**. The agent's output streams in live, and the page shows the exact command it runs. Run it on your own computer only: it uses the keys in `.env`.

### Short commands

`DEFAULT_REPO` and `REPO_SETTINGS` in `config.py` hold the repo and its test command, so the common cases are short:

```bash
uv run main.py --issue 45 --allow-push                 # fix issue #45, open a PR
uv run main.py --issue 45 --allow-push --auto-merge    # ...then review and merge it
uv run main.py --merge-pr 44 --allow-push              # review PR #44, merge if it passes
uv run main.py --issue 45                              # safe: fix and commit locally only
```

### Run the agent

```bash
# works on the calculator/ folder by default
uv run main.py "the calculator gives wrong answers, fix it"

# work on a different folder
uv run main.py "find and fix the bug" --dir path/to/project

# print every tool call and token counts
uv run main.py "what does this project do?" --verbose

# use NVIDIA Nemotron instead of Gemini; needs NVIDIA_API_KEY in .env
uv run main.py "find and fix the bug" --dir path/to/project --provider nvidia

# choose the test command yourself
uv run main.py "fix the failing test" --dir path/to/project --test-cmd "pytest -q tests/"

# work on a real repo: fix, commit to a branch, push
git clone https://github.com/you/some-repo workspace/some-repo
uv run main.py "fix the bug in parse(), commit it to a new branch and push it" --dir workspace/some-repo --allow-push

# GitHub issue -> fix -> PR -> self-review -> merge (closes the issue)
uv run main.py "fix issue #12" --repo you/some-repo --github --allow-push --auto-merge

# review an existing pull request and merge it if the tests pass (no code edits)
uv run main.py "review and merge PR #13" --repo you/some-repo --github --allow-push --merge-pr 13
```

When the agent says it's done, its work is checked with the project's tests (`tests.py`, `pytest`, or `--test-cmd`). If the project has no tests, the agent's answer is printed without that check. `workspace/` is git-ignored, so you can clone repos there for the agent to work on.

### Run the benchmark

```bash
uv run benchmark/run_benchmark.py            # all 16 tasks, with symptom hints
uv run benchmark/run_benchmark.py --vague    # all 16 tasks, no hints
uv run benchmark/run_benchmark.py 3          # only the first 3 tasks (quick check)
uv run benchmark/run_benchmark.py --task calc_05_history_swapped   # one task
```

A full run takes about 10–20 minutes on the free tier because of rate limits. Afterwards, each task's folder has an `agent_log.txt` showing what the agent did:

```
benchmark/runs/<task_name>/agent_log.txt
```

---

## Project structure

```
main.py                 command-line options; starts the agent
agent/agent_loop.py     the agent loop, retries, test feedback loop, which tools each run gets
call_function.py        the list of local tools; runs the tool the model asked for
config.py               models, limits, default repo and per-repo settings
ui.py                   the demo web UI (Streamlit)
functions/              the agent's tools (tree, search, read, run, test, edit, write, git)
calculator/             a sample project to try the agent on by hand
workspace/              (git-ignored) clone repos here for the agent to work on

projects/               clean projects used by the benchmark
  calculator/
  todo/
  textutils/            each has tests.py (visible) and hidden_tests.py (grading)

benchmark/
  tasks.py              the 16 bugs: which project and file, what to change, and the prompt
  run_benchmark.py      runs the benchmark and prints the results table
```

### Adding a benchmark task

1. Put a working project in `projects/<name>/` with a `tests.py` and a `hidden_tests.py` that both pass.
2. Add an entry to `benchmark/tasks.py` with the project, the file, the exact text to break (`old`), what to replace it with (`new`), and a prompt.

---

## Limitations and next steps

- **The bugs are small.** Each task is a one-line bug in a project of one or two files. Real bugs are often spread across several files.
- **The path check uses a simple prefix comparison.** A sibling folder whose name starts with the working folder's name (e.g. `calculator2` next to `calculator`) could slip through. Switching to `os.path.commonpath` would fix it.
- **One run per task.** LLM output varies between runs, so a single pass or fail can be luck. Running each task several times would measure reliability.
- **Planned improvements:**
  - GitHub integration through MCP: read issues and open pull requests, so "fix issue #3" goes from issue to PR
  - detect when the agent repeats the same action and tell it to change approach
  - discourage unrelated rewrites of working code
  - harder tasks: multi-file projects and two bugs at once
  - compare different models on the same benchmark
