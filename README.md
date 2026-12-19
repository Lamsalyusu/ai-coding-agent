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
1. Gemini reads your request and picks a tool  (read, run, or edit a file)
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
| `get_files_info` | List files in a folder |
| `get_file_contents` | Read a file |
| `run_python_file` | Run a Python file (with optional arguments) |
| `edit_file` | Replace one exact snippet of text in a file |
| `write_file` | Create or overwrite a whole file |

Every tool checks that paths stay inside the working folder, so the agent can't read or change files outside it.

---

## Key features

**1. Targeted edits (`edit_file`)**
Initially the agent could only overwrite whole files, which was error-prone and token-heavy. I added a targeted edit tool using exact-match search-and-replace with a uniqueness check, so the model must give enough context to identify the right location, and errors are returned to the model so it can self-correct.

**2. Test-driven feedback loop**
The agent doesn't get to decide on its own that it's finished. When it says "done", the program runs the project's tests. If they fail, the test output goes back to the model and it has to try again (up to 3 times).

**3. Rate-limit handling**
The Gemini free tier allows 15 requests per minute. When the API says "too many requests", the agent waits the time the API suggests and retries, instead of crashing.

**4. Works on any folder (`--dir`)**
The agent isn't tied to one project: `--dir` chooses the folder it works in.

**5. An evaluation benchmark**
See [Benchmark](#benchmark) below.

**6. Bug fixes in the original tools**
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
| **Hidden tests, no hint** | **12/16** |

With hidden tests and no hints:

| Bug type | Score |
|---|---|
| Bugs the visible tests catch | 7/7 |
| Bugs only the hidden tests catch | 5/9 |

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
```

### Run the agent

```bash
# works on the calculator/ folder by default
uv run main.py "the calculator gives wrong answers, fix it"

# work on a different folder
uv run main.py "find and fix the bug" --dir path/to/project

# print every tool call and token counts
uv run main.py "what does this project do?" --verbose
```

The agent's feedback loop expects a `tests.py` in the target folder.

### Run the benchmark

```bash
uv run benchmark/run_benchmark.py            # all 16 tasks, with symptom hints
uv run benchmark/run_benchmark.py --vague    # all 16 tasks, no hints
uv run benchmark/run_benchmark.py 3          # only the first 3 tasks (quick check)
```

A full run takes about 10–20 minutes on the free tier because of rate limits. Afterwards, each task's folder has an `agent_log.txt` showing what the agent did:

```
benchmark/runs/<task_name>/agent_log.txt
```

---

## Project structure

```
main.py                 the agent loop, retries, feedback loop, command-line options
call_function.py        runs the tool the model asked for
functions/              the agent's tools (read, list, run, edit, write)
calculator/             a sample project to try the agent on by hand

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
  - detect when the agent repeats the same action and tell it to change approach
  - discourage unrelated rewrites of working code
  - harder tasks: multi-file projects and two bugs at once
  - compare different models on the same benchmark
