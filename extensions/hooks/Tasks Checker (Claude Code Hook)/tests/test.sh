#!/bin/sh
# ===================================================================
# Tests Of The Tasks Checker Hook :: Needs Only git
# -------------------------------------------------------------------
# Runs tasks-checker.sh against throwaway repositories in a temporary
# folder, with its own git identity, and feeds it the Stop event the
# way Claude Code does. Nothing outside the temporary folder changes.
#
#   sh tests/test.sh             from the folder of the hook
#
# Exit status: 0 when every test passes, 1 otherwise.
# ===================================================================

set -u
LC_ALL=C
export LC_ALL

here=$(cd "$(dirname "$0")/.." && pwd)
hook="$here/tasks-checker.sh"
base=$(mktemp -d 2> /dev/null || mktemp -d -t tasks-checker)
trap 'rm -rf "$base"' EXIT INT TERM

GIT_CONFIG_GLOBAL="$base/gitconfig"
GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL GIT_CONFIG_NOSYSTEM
git config --global user.name "Tasks Checker Tests"
git config --global user.email "tests@example.invalid"
git config --global init.defaultBranch master
git config --global core.autocrlf false

passed=0
failed=0
status=0
STOP='{"session_id": "test", "hook_event_name": "Stop", "stop_hook_active": false}'
AGAIN='{"session_id": "test", "hook_event_name": "Stop", "stop_hook_active": true}'


# fresh <name>: a repository with one commit and an open task
fresh() {
    repo="$base/$1"
    mkdir -p "$repo/docs/tasks"
    cd "$repo" || exit 1
    git init -q
    printf 'print(1)\n' > app.py
    printf '## 2026-11-30\n\n  - [ ] **Fix app.** Done when it prints 2.\n' > docs/tasks/pending.md
    git add -A
    git commit -q -m "first"
}

# run <event>: run the hook, keep its exit status and its stderr
run() {
    printf '%s' "$1" | sh "$hook" > /dev/null 2> "$base/stderr"
    status=$?
}

# expect <status> <test name>
expect() {
    if [ "$status" -eq "$1" ]; then
        passed=$((passed + 1))
        printf 'PASS %s\n' "$2"
    else
        failed=$((failed + 1))
        printf 'FAIL %s: exit %s, expected %s\n' "$2" "$status" "$1"
        sed 's/^/     /' "$base/stderr"
    fi
}


fresh first-run
run "$STOP"; expect 0 "the first run only records the baseline"
printf 'print(2)\n' > app.py
run "$STOP"; expect 2 "a change with an untouched checklist asks for a check"
grep -q '1 open task' "$base/stderr" && grep -q 'docs/tasks/pending.md' "$base/stderr"
status=$?; expect 0 "the message names the checklist and the open tasks"
run "$STOP"; expect 0 "the same state is not checked twice"

fresh edited-list
run "$STOP"
printf 'print(2)\n' > app.py
sed 's/- \[ \]/- [x]/' docs/tasks/pending.md > docs/tasks/pending.tmp && mv docs/tasks/pending.tmp docs/tasks/pending.md
run "$STOP"; expect 0 "a change with an edited checklist passes"

fresh continued
run "$STOP"
printf 'print(2)\n' > app.py
run "$AGAIN"; expect 0 "a turn that continued because of a stop hook passes"
run "$STOP"; expect 0 "and its state counts as checked"

fresh committed
run "$STOP"
printf 'print(2)\n' > app.py
git commit -q -am "second"
run "$STOP"; expect 2 "a commit counts as a change"

fresh untracked
run "$STOP"
printf 'new\n' > new.py
run "$STOP"; expect 2 "a new file counts as a change"
printf 'newer\n' > new.py
run "$STOP"; expect 2 "a changed new file counts as a change"

fresh all-done
sed 's/- \[ \]/- [x]/' docs/tasks/pending.md > docs/tasks/pending.tmp && mv docs/tasks/pending.tmp docs/tasks/pending.md
git commit -q -am "done"
run "$STOP"
printf 'print(2)\n' > app.py
run "$STOP"; expect 0 "a checklist without open tasks passes"

fresh no-list
git rm -q docs/tasks/pending.md
git commit -q -m "no list"
run "$STOP"
printf 'print(2)\n' > app.py
run "$STOP"; expect 0 "a repository without a checklist passes"

fresh root-list
git mv docs/tasks/pending.md tasks.md
git commit -q -m "root list"
run "$STOP"
printf 'print(2)\n' > app.py
run "$STOP"; expect 0 "a tasks.md at the root is not read"

fresh old-list
git mv docs/tasks/pending.md docs/tasks.md
git commit -q -m "old list"
run "$STOP"
printf 'print(2)\n' > app.py
run "$STOP"; expect 0 "docs/tasks.md, the old default, is not read"

fresh previous-list
git mv docs/tasks/pending.md docs/tasks/tasks.md
git commit -q -m "previous list"
run "$STOP"
printf 'print(2)\n' > app.py
run "$STOP"; expect 0 "docs/tasks/tasks.md, the previous default, is not read"

fresh custom-list
git mv docs/tasks/pending.md TODO.md
git commit -q -m "custom list"
TASKS_CHECKER_FILE=TODO.md
export TASKS_CHECKER_FILE
run "$STOP"
printf 'print(2)\n' > app.py
run "$STOP"; expect 2 "TASKS_CHECKER_FILE names another checklist"
unset TASKS_CHECKER_FILE

fresh subfolder
run "$STOP"
mkdir -p src
printf 'x\n' > src/mod.py
cd src || exit 1
run "$STOP"; expect 2 "the hook finds the root from a subfolder"

fresh unusual-name
run "$STOP"
printf 'new\n' > "caf$(printf '\303\251') \"draft\".py"
run "$STOP"; expect 2 "a new file with an unusual name counts as a change"
printf 'newer\n' > "caf$(printf '\303\251') \"draft\".py"
run "$STOP"; expect 2 "a changed file with an unusual name counts as a change"

fresh skipped-task
printf '  - [ ] **Ship.** Done when it ships. Waiting for the vendor.\n' > docs/tasks/pending.md
git commit -q -am "waiting"
TASKS_CHECKER_SKIP='Waiting for'
export TASKS_CHECKER_SKIP
run "$STOP"
printf 'print(2)\n' > app.py
run "$STOP"; expect 0 "a task that matches TASKS_CHECKER_SKIP is not open"
printf '  - [ ] **Fix app.** Done when it prints 2.\n' >> docs/tasks/pending.md
git commit -q -am "another"
run "$STOP"
printf 'print(3)\n' > app.py
run "$STOP"; expect 2 "the other open tasks still count"
grep -q '1 open task' "$base/stderr"
status=$?; expect 0 "the message counts only the tasks that are not skipped"
unset TASKS_CHECKER_SKIP

mkdir -p "$base/plain"
cd "$base/plain" || exit 1
run "$STOP"; expect 0 "a folder outside git passes"

command=$(sed -n 's/.*"command": "\(.*\)"$/\1/p' "$here/settings.json.template" | sed 's/\\"/"/g')
CLAUDE_PROJECT_DIR="$base/plain" sh -c "$command" < /dev/null > /dev/null 2>&1
status=$?; expect 0 "the settings command passes when the script is missing"
fresh settings-command
mkdir -p .claude/hooks
cp "$hook" .claude/hooks/tasks-checker.sh
printf '%s' "$STOP" | CLAUDE_PROJECT_DIR="$repo" sh -c "$command" > /dev/null 2>&1
printf 'print(2)\n' > app.py
printf '%s' "$STOP" | CLAUDE_PROJECT_DIR="$repo" sh -c "$command" > /dev/null 2>&1
status=$?; expect 2 "the settings command runs the script when it is there"

repo="$base/no-commit"
mkdir -p "$repo/docs/tasks"
cd "$repo" || exit 1
git init -q
printf '  - [ ] **Start.** Done when it runs.\n' > docs/tasks/pending.md
run "$STOP"
printf 'x\n' > app.py
run "$STOP"; expect 2 "a repository without a commit works"

sh "$hook" --help > "$base/stderr" 2>&1
status=$?; expect 0 "--help exits 0"
grep -q 'Tasks Checker' "$base/stderr"
status=$?; expect 0 "--help prints the header"

printf '\n%s passed, %s failed\n' "$passed" "$failed"
[ "$failed" -eq 0 ]
