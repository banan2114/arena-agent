Fix Codacy critical finding on #894 (tests/test_bin_exec_mode_451.py)

## What
- Use a literal argv ["git", "ls-files", "-s", "bin"] instead of a variable executable path. Codacy: "Detected subprocess function 'run' without a static string" (critical).
- Keep the shutil.which("git") presence check, which skips the test when git is missing.
- Remove the nosec comment added in 02c, which is no longer accurate.
- Same call form as the other git tests in tests/ (17 files).

## Testing
- tests/test_bin_exec_mode_451.py, tests/test_git_budget.py, tests/test_node_budget.py: 12 passed.
- ruff check tests/test_bin_exec_mode_451.py: passed.
