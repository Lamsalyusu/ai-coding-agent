import argparse
import os
import shutil
import subprocess
import sys
import time

from tasks import TASKS

PROJECTS = "projects"
RUNS = "benchmark/runs"
VAGUE_PROMPT = "There is a bug somewhere in this project. Find it and fix it."
TEST_FILES = ["tests.py", "hidden_tests.py"]


def run_tests(folder, test_file):
    # -B: don't write .pyc cache files
    result = subprocess.run([sys.executable, "-B", test_file], cwd=folder,
                            capture_output=True, text=True, timeout=30)
    return result.returncode == 0


def clear_pycache(folder):
    # a stale .pyc can hide a same-size edit (e.g. "a - b" -> "a + b")
    for root, dirs, _ in os.walk(folder):
        if "__pycache__" in dirs:
            shutil.rmtree(os.path.join(root, "__pycache__"))


def grade(source, folder):
    # copy in fresh copies of both test files (so edited tests don't count),
    # run them, then remove the hidden ones again so the agent never sees them
    clear_pycache(folder)
    results = {}
    for test_file in TEST_FILES:
        shutil.copy(os.path.join(source, test_file), os.path.join(folder, test_file))
        results[test_file] = run_tests(folder, test_file)
    os.remove(os.path.join(folder, "hidden_tests.py"))
    return results["tests.py"], results["hidden_tests.py"]


def make_task_folder(task):
    source = os.path.join(PROJECTS, task["project"])
    folder = os.path.join(RUNS, task["name"])

    # fresh copy of the clean project, without the hidden tests
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(source, folder,
                    ignore=shutil.ignore_patterns("__pycache__", "hidden_tests.py"))

    # plant the bug
    path = os.path.join(folder, task["file"])
    with open(path) as f:
        content = f.read()
    with open(path, "w") as f:
        f.write(content.replace(task["old"], task["new"]))

    return source, folder


def run_task(task, vague, agent_args):
    print(f"\n=== {task['name']} ({task['level']}) ===")
    source, folder = make_task_folder(task)

    visible_before, hidden_before = grade(source, folder)
    if visible_before and hidden_before:
        print("Skipping: bug didn't break any test")
        return None

    prompt = VAGUE_PROMPT if vague else task["prompt"]

    start = time.time()
    try:
        agent = subprocess.run(
            [sys.executable, "main.py", prompt, "--dir", folder, *agent_args],
            capture_output=True, text=True, timeout=900,
        )
        stdout, stderr, crashed = agent.stdout, agent.stderr, agent.returncode != 0
    except subprocess.TimeoutExpired as e:
        # a stuck agent counts as a failure instead of stopping the whole benchmark
        stdout = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr, crashed = "Agent timed out after 900 seconds", True
    seconds = time.time() - start
    steps = stdout.count("Calling function")

    # save what the agent did, so failures can be inspected later
    with open(os.path.join(folder, "agent_log.txt"), "w") as f:
        f.write(f"PROMPT: {prompt}\n\n{stdout}\n{stderr}")

    visible, hidden = grade(source, folder)
    passed = visible and hidden

    print("PASS" if passed else "FAIL", f"- {steps} steps, {seconds:.0f}s",
          f"(visible tests {'pass' if visible else 'FAIL'}, hidden tests {'pass' if hidden else 'FAIL'})")
    if crashed:
        print("Agent crashed:", stderr.strip().splitlines()[-1:])
    return passed, visible, hidden, not visible_before, steps, seconds


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("limit", nargs="?", type=int, help="only run the first N tasks")
    parser.add_argument("--vague", action="store_true",
                        help="give every task the same no-hint prompt instead of its bug report")
    parser.add_argument("--task", help="only run the task with this name")
    parser.add_argument("--provider", help="passed on to the agent (gemini or nvidia)")
    parser.add_argument("--model", help="passed on to the agent")
    args = parser.parse_args()

    agent_args = []
    if args.provider:
        agent_args += ["--provider", args.provider]
    if args.model:
        agent_args += ["--model", args.model]

    tasks = TASKS[: args.limit] if args.limit else TASKS
    if args.task:
        tasks = [t for t in TASKS if t["name"] == args.task]

    results = []
    for task in tasks:
        result = run_task(task, args.vague, agent_args)
        if result is not None:
            results.append((task, *result))

    mode = "vague prompt" if args.vague else "symptom prompts"
    print(f"\n===== RESULTS ({mode}{', ' + ' '.join(agent_args) if agent_args else ''}) =====")
    print(f"{'task':34} {'level':7} {'result':6} {'visible':8} {'hidden':7} {'steps':>5} {'time':>5}")
    for task, passed, visible, hidden, bug_visible, steps, seconds in results:
        name = task["name"] + ("" if bug_visible else " *")
        print(f"{name:34} {task['level']:7} {'PASS' if passed else 'FAIL':6} "
              f"{'pass' if visible else 'FAIL':8} {'pass' if hidden else 'FAIL':7} "
              f"{steps:5} {seconds:4.0f}s")

    score = sum(1 for r in results if r[1])
    print(f"\nScore: {score}/{len(results)}")
    print("* = the visible tests didn't catch this bug, only the hidden tests did")
    print(f"Agent logs: {RUNS}/<task>/agent_log.txt")


main()
