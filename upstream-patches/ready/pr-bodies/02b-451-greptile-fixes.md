Fix review comments on #894 (greptile)

## What
- tests/test_bin_exec_mode_451.py: use git_timeout() instead of a hardcoded timeout=30.
- A git failure in a real checkout (timeout, broken index) now fails the test. It skips only when there is no .git at all (plain copy or release ZIP).
- tests/test_git_budget.py: register test_bin_exec_mode_451.py in GIT_MODULES.

## Why
Full suite: test_no_test_module_hardcodes_a_git_subprocess_timeout and test_the_module_list_has_not_gone_stale failed on the new test. The focused test passed while the full suite failed.

## Testing
- tests/test_bin_exec_mode_451.py, tests/test_git_budget.py, tests/test_node_budget.py: 12 passed.
- Without the change to bin/ (parent commit), tests/test_bin_exec_mode_451.py fails (1 failed).
