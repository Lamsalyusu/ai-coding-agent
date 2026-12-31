import json
import re

class MergeGuard:
    """Safety rules for --auto-merge, enforced in code rather than only asked for in the prompt.

    The agent may merge a pull request only if:
      1. it opened that pull request itself, in this run, or the user named it
         with --merge-pr, and
      2. the last test run passed, with no file edits since then.
    """

    def __init__(self, approved_prs=()):
        # PRs the user named with --merge-pr count as allowed from the start
        self.opened_prs = set(approved_prs)
        self.tests_passed = False

    def install(self, funcs):
        # wrap the tools whose results the rules depend on
        funcs["run_tests"] = self._watch_tests(funcs["run_tests"])
        for name in ("edit_file", "write_file"):
            if name in funcs:   # not there in --merge-pr review mode
                funcs[name] = self._watch_edits(funcs[name])
        if "github_create_pull_request" in funcs:
            funcs["github_create_pull_request"] = self._watch_pr(funcs["github_create_pull_request"])
        funcs["github_merge_pull_request"] = self._guard_merge(funcs["github_merge_pull_request"])

    def _watch_tests(self, run_tests):
        def wrapped(working_directory, **args):
            result = run_tests(working_directory, **args)
            self.tests_passed = result.startswith("Tests PASSED")
            return result
        return wrapped

    def _watch_edits(self, tool):
        def wrapped(working_directory, **args):
            # any edit means the last test result no longer describes the code
            self.tests_passed = False
            return tool(working_directory, **args)
        return wrapped

    def _watch_pr(self, create_pr):
        def wrapped(working_directory, **args):
            result = create_pr(working_directory, **args)
            number = pr_number_from_result(result)
            if number is not None:
                self.opened_prs.add(number)
            return result
        return wrapped

    def _guard_merge(self, merge_pr):
        def wrapped(working_directory, **args):
            try:
                number = int(args.get("pullNumber"))
            except (TypeError, ValueError):
                return "Error: pullNumber must be the number of the pull request"
            if number not in self.opened_prs:
                return f"Error: not allowed to merge #{number}; you can only merge a pull request you opened in this run or one the user named with --merge-pr"
            if not self.tests_passed:
                return "Error: not allowed to merge; run the tests (after your last edit) and make sure they pass first"
            return merge_pr(working_directory, **args)
        return wrapped

def pr_number_from_result(result):
    # GitHub's answer is JSON with a "number" or a URL like .../pull/44
    try:
        data = json.loads(result)
        if isinstance(data, dict) and isinstance(data.get("number"), int):
            return data["number"]
    except (json.JSONDecodeError, TypeError):
        pass
    match = re.search(r"/pull/(\d+)", str(result))
    return int(match.group(1)) if match else None
