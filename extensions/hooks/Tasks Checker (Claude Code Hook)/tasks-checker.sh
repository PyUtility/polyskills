#!/bin/sh
# ===================================================================
# Tasks Checker :: A Claude Code Stop Hook, Needs Only git
# -------------------------------------------------------------------
# Keeps a Markdown task checklist up to date. When Claude finishes a
# turn in which files changed, and the checklist still has open tasks
# but was not touched, the hook stops Claude once and asks it to tick
# every task that the turn completed. Claude judges what is done; the
# hook only makes sure that it looks.
#
#   sh tasks-checker.sh < event.json     what Claude Code runs
#   sh tasks-checker.sh --help           print this header
#
# The checklist is the first file found of $TASKS_CHECKER_FILE and
# docs/tasks/tasks.md, relative to the repository root. An open task
# is a line that starts with "- [ ]" ("*" and "+" too). A line that
# matches the extended regular expression $TASKS_CHECKER_SKIP does
# not count as open, for example a task that waits for someone else.
#
# The fingerprint of the last check is kept in the git directory, in
# the file tasks-checker, so it is never committed. The first run in
# a clone only records it.
#
# Exit status: 2 asks Claude to check the tasks (the message is on
# stderr); 0 in every other case, errors included, so that the hook
# never keeps Claude from stopping because of itself.
#
# POSIX sh on purpose: it runs in dash, busybox, Git Bash, and macOS.
# ===================================================================

set -u
LC_ALL=C
export LC_ALL

case ${1:-} in
    -h | --help)
        sed -n '3,28p' "$0" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
esac

# the event of Claude Code; only stop_hook_active matters here, and a
# terminal on stdin means no event, so nothing is read from it
event=
[ -t 0 ] || event=$(cat 2> /dev/null | tr -d ' \t\r\n')
case $event in
    *'"stop_hook_active":true'*) active=1 ;;
    *) active=0 ;;
esac

root=$(git rev-parse --show-toplevel 2> /dev/null) || exit 0
cd "$root" || exit 0
gitdir=$(git rev-parse --absolute-git-dir 2> /dev/null) || exit 0

tasks=
for candidate in "${TASKS_CHECKER_FILE:-}" docs/tasks/tasks.md; do
    if [ -n "$candidate" ] && [ -f "$candidate" ]; then
        tasks=$candidate
        break
    fi
done
[ -n "$tasks" ] || exit 0


# HEAD, the staged and unstaged changes, and the untracked files with
# their content, all outside the checklist; one hash for the lot. The
# names come from -z, so git never quotes an unusual one, and a single
# hash-object call hashes every untracked file.
work_fingerprint() {
    {
        git rev-parse -q --verify HEAD
        git diff --cached --no-ext-diff -- . ":(exclude)$tasks"
        git diff --no-ext-diff -- . ":(exclude)$tasks"
        untracked=$(git ls-files -z --others --exclude-standard \
            -- . ":(exclude)$tasks" | tr '\000' '\n')
        if [ -n "$untracked" ]; then
            printf '%s\n' "$untracked"
            printf '%s\n' "$untracked" | git hash-object --stdin-paths
        fi
    } 2> /dev/null | git hash-object --stdin
}


work=$(work_fingerprint) || exit 0
list=$(git hash-object -- "$tasks" 2> /dev/null) || exit 0
state="$gitdir/tasks-checker"

last=
[ -f "$state" ] && last=$(cat "$state" 2> /dev/null)
printf '%s %s\n' "$work" "$list" > "$state" 2> /dev/null

# the first run, or a turn that already continued because of this hook
[ -n "$last" ] || exit 0
[ "$active" -eq 0 ] || exit 0

last_work=${last%% *}
last_list=${last#* }

# nothing changed since the last check, or the checklist was edited
[ "$work" != "$last_work" ] || exit 0
[ "$list" = "$last_list" ] || exit 0

skip=${TASKS_CHECKER_SKIP:-}
open=$(grep '^[[:space:]]*[-*+] \[ \]' "$tasks" 2> /dev/null |
    if [ -n "$skip" ]; then grep -Ev -- "$skip"; else cat; fi |
    grep -c .) || open=0
[ "$open" -gt 0 ] || exit 0

cat >&2 << EOF
Tasks Checker: files changed since $tasks was last updated, and it has $open open task(s). Read $tasks and tick every
task that this work completed, adding "(done $(date +%Y-%m-%d))" to its line. A task is complete only when every
condition it names holds, tests included. If none is complete, change nothing and finish.
EOF
exit 2
