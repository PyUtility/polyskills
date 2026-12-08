<div align = "center">

# Revalidate On Done

</div>

<div align = "justify">

`/park-and-replay --revalidate-on-done` checks the finished branch before the merge question. It runs only when the
user gives the flag, and only after every group is decided, so the checks see the branch as it would be merged.

## Find The Checks

  1. Look for the checks the project already runs, in this order: its CI workflows (such as `.github/workflows/` or
     `.gitlab-ci.yml`), its task runner (such as a `Makefile`, the scripts of `package.json`, `tox.ini`, `noxfile.py`,
     or `pyproject.toml`), and its instruction and contributor files (such as `AGENTS.md`, `CLAUDE.md`,
     `CONTRIBUTING.md`, or `README.md`).
  2. Take the tests, linters, type checks, and build that run on this machine. Leave out a step that deploys,
     publishes, or needs a secret, and name it in the report as not run.
  3. When the project names no check, ask the user which to run. Never invent a test suite.
  4. Install nothing to run a check. When a tool is missing, name it in the report.

## Run Them

  * Run each check on the tip of the branch, with a clean working tree, as the project runs it: the same command, from
    the same folder, without a flag that hides a failure.
  * When a check fails, offer to run it on the starting commit in a temporary worktree (`git worktree add --detach`),
    so the report can say whether the replay caused the failure. Remove that worktree afterwards.

## Report

For each check, give the command and the result. For a failure, add the lines of the output that show why. Then list
the checks that did not run, each with the reason.

## When A Check Fails

  * Do not ask to merge yet. Offer the choices: fix it as a new group, shown and decided like every other one; merge
    anyway; or stop and keep the branch.
  * Never edit a test, a check, or its settings to get a pass, and never skip a hook.

</div>
