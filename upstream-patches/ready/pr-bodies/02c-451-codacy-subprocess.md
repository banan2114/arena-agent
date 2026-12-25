Address Codacy findings on #894 (tests/test_bin_exec_mode_451.py)

## What
- Resolve git with shutil.which() and call the absolute path, so the call does not depend on PATH order (Codacy: "Starting a process with a partial executable path").
- Skip the test if git is not installed.
- Mark the subprocess call with a nosec comment: argv is a fixed list, no shell, no input (Codacy: "subprocess call - check for execution of untrusted input"; "Consider possible security implications ... subprocess module").

## Testing
- tests/test_bin_exec_mode_451.py, tests/test_git_budget.py, tests/test_node_budget.py: 12 passed.
- ruff check tests/test_bin_exec_mode_451.py: passed.
