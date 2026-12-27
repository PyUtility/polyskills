#!/bin/sh
# ===================================================================
# Vendor-Agnostic Layout Check :: Read-Only, Needs Only git
# -------------------------------------------------------------------
# Proves that a repository follows the layout /vendor-agnostic builds:
# thin entry points, one routed AGENTS.md, shared skills and agents
# under .agents/, vendor folders that only point at them, and pages
# under docs/ whose links resolve. It runs on Linux, macOS, WSL and
# Git Bash, and writes nothing, not even a temporary file.
#
#   sh check.sh                  check every entry point that exists
#   sh check.sh claude copilot   also require these vendors
#   sh check.sh all              also require every vendor
#
# From PowerShell, let git start the shell it ships with:
#
#   git -c "alias.va=!sh '<folder>/scripts/check.sh'" va all
#
# Each line starts with PASS, WARN or FAIL. A FAIL must be fixed, and a
# WARN must be fixed or explained. Exit status: 0 without a FAIL, 1
# with one, 2 when the check cannot run.
#
# POSIX sh and awk on purpose: no arrays, no `local`, and no interval
# expressions, so dash, busybox, BSD awk and mawk all run it.
# ===================================================================

set -u
LC_ALL=C
export LC_ALL

ENTRY_LINES=14       # an entry point stays under 15 lines
AGENTS_LINES=200     # AGENTS.md is loaded on every request
AGENTS_BYTES=24000   # Antigravity cuts a rule file here; Codex stops at 32 KiB
GUARDRAILS=10
REGISTRY_ROWS=15     # past this, the registry moves to SKILLS.md
POINTER_LINES=25
DUPLICATE_CHARS=140
PAGE_LINES=200       # a page past this is split along its parts

root=$(git rev-parse --show-toplevel 2> /dev/null) || {
    echo "check.sh: run it inside a git repository" >&2
    exit 2
}
cd "$root" || exit 2

wanted=" "
for argument in "$@"; do
    name=$(printf '%s' "$argument" | tr 'A-Z' 'a-z')
    case "$name" in
        all | claude | codex | copilot | cursor | gemini | opencode) wanted="$wanted$name " ;;
        *)
            echo "check.sh: unknown vendor '$argument' (claude, codex, copilot, cursor, gemini, opencode, all)" >&2
            exit 2
            ;;
    esac
done

# every file git tracks or would track; a file that only differs in
# case, or sits behind .gitignore, is not in this list
FILES=$(git -c core.quotepath=off ls-files -co --exclude-standard | sort -u)

pass() { printf 'PASS  %s\n' "$*"; }
warn() { printf 'WARN  %s\n' "$*"; }
fail() { printf 'FAIL  %s\n' "$*"; }

wants() {
    case "$wanted" in *" all "* | *" $1 "*) return 0 ;; *) return 1 ;; esac
}

lines() { awk 'END { print NR }' "$1"; }
bytes() { wc -c < "$1" | tr -d ' '; }

# "<line>TAB<text>" of a Markdown file, without fenced blocks and code spans
prose() {
    awk '
        { sub(/\r$/, "") }
        /^[ \t]*(```|~~~)/ { fence = !fence; next }
        fence { next }
        { gsub(/``[^`]*``/, ""); gsub(/`[^`]*`/, ""); print FNR "\t" $0 }
    ' "$1"
}

# every code span of a Markdown file, one per line
spans() {
    awk '
        { sub(/\r$/, "") }
        /^[ \t]*(```|~~~)/ { fence = !fence; next }
        fence { next }
        {
            text = $0
            while (match(text, /`[^`]+`/)) {
                print substr(text, RSTART + 1, RLENGTH - 2)
                text = substr(text, RSTART + RLENGTH)
            }
        }
    ' "$1"
}

# "<key>TAB<value>" for every top-level frontmatter key, with folded
# lines joined and quotes removed, so two spellings of one value match
frontmatter() {
    awk '
        function flush_key() {
            if (key == "") return
            gsub(/^[ \t]+|[ \t]+$/, "", value)
            if (value ~ /^".*"$/ || value ~ /^\047.*\047$/) value = substr(value, 2, length(value) - 2)
            gsub(/[ \t]+/, " ", value)
            print key "\t" value
            key = ""
        }
        { sub(/\r$/, "") }
        NR == 1 { if ($0 != "---") exit; next }
        $0 == "---" { exit }
        /^[A-Za-z_][A-Za-z0-9_-]*:/ {
            flush_key()
            key = $0
            sub(/:.*/, "", key)
            value = $0
            sub(/^[^:]*:[ \t]*/, "", value)
            if (value ~ /^[>|][+-]?[ \t]*$/) value = ""
            next
        }
        {
            gsub(/^[ \t]+|[ \t]+$/, "")
            if ($0 != "") value = (value == "" ? $0 : value " " $0)
        }
        END { flush_key() }
    ' "$1"
}

field() { frontmatter "$1" | awk -F '\t' -v key="$2" '$1 == key { print $2; exit }'; }

# lines whose text, outside code, holds an @path that a tool would expand
bare_imports() {
    prose "$1" | awk '
        { line = $1; sub(/^[0-9]+\t/, "") }
        /(^|[ \t(])@[A-Za-z0-9_.~\/-]/ { printf "%s ", line }
    '
}

imports_agents() {
    prose "$1" | awk '
        { sub(/^[0-9]+\t/, ""); gsub(/^[ \t]+|[ \t]+$/, "") }
        $0 == "@AGENTS.md" || $0 == "@./AGENTS.md" { found = 1 }
        END { exit !found }
    '
}

# "<mode> <blob>" of an exact path in the index, empty when untracked
indexed() {
    git -c core.quotepath=off ls-files -s -- "$1" | awk -F '\t' -v path="$1" '
        $2 == path { split($1, part, " "); print part[1], part[2]; exit }
    '
}

shared_skills() { printf '%s\n' "$FILES" | grep -E '(^|/)\.agents/skills/[^/]+/SKILL\.md$'; }
shared_agents() { printf '%s\n' "$FILES" | grep -E '(^|/)\.agents/agents/[^/]+\.md$'; }

registered() { grep -qF "$1" AGENTS.md 2> /dev/null || grep -qF "$1" SKILLS.md 2> /dev/null; }

# the decisions directory an instruction file records: a line such as
# "Architecture decision records live in `docs/adr/`", or a line that
# speaks of decisions or ADRs and routes to `<directory>/README.md`
recorded_decisions() {
    awk '
        function keep(path) {
            sub(/^(\.\/)+/, "", path)
            sub(/\/+$/, "", path)
            if (path == "" || path == "docs" || path == "doc" || path ~ /[<{*]/) return 0
            if (path ~ /^\// || path ~ /(^|\/)\.\.(\/|$)/) return 0
            print path
            return 1
        }
        { sub(/\r$/, "") }
        /^[ \t]*(```|~~~)/ { fence = !fence; next }
        fence { next }
        {
            line = tolower($0)
            if (match(line, /(decision records?|adrs?) (live|are kept|are) in `[^`]+`/)) {
                path = substr($0, RSTART, RLENGTH - 1)
                sub(/^[^`]*`/, "", path)
                if (keep(path)) exit
            }
            if (line !~ /decision|(^|[^a-z0-9])adrs?([^a-z0-9]|$)|why something is the way it is/) next
            # another row may mention a decision, such as the pricing
            # decisions of an application, and route to its own index: a
            # path counts when it names decisions, or when the row asks why
            why = (line ~ /why something is the way it is/)
            text = $0
            while (match(text, /`[^`]+`/)) {
                path = substr(text, RSTART + 1, RLENGTH - 2)
                text = substr(text, RSTART + RLENGTH)
                if (!why && tolower(path) !~ /decision|(^|[^a-z0-9])adrs?([^a-z0-9]|$)/) continue
                if (path ~ /\/README\.md$/) {
                    sub(/\/README\.md$/, "", path)
                    if (keep(path)) exit
                }
            }
        }
    ' "$1"
}

# the decisions directory, in the order of the layout contract: the one
# the user names, which a script cannot know; the one a line or routing
# row records in AGENTS.md, else in CLAUDE.md, GEMINI.md, or
# .github/copilot-instructions.md, or a path in .adr-dir; one that
# already holds numbered records; else docs/decisions. Sets DECISIONS,
# without a trailing slash, and DECISIONS_FROM.
decisions_dir() {
    for file in AGENTS.md CLAUDE.md GEMINI.md .github/copilot-instructions.md; do
        [ -f "$file" ] || continue
        DECISIONS=$(recorded_decisions "$file")
        if [ -n "$DECISIONS" ]; then
            DECISIONS_FROM="recorded in $file"
            return
        fi
    done
    if [ -f .adr-dir ]; then
        DECISIONS=$(awk '
            { sub(/\r$/, ""); gsub(/^[ \t]+|[ \t]+$/, "") }
            $0 != "" {
                sub(/^(\.\/)+/, "")
                sub(/\/+$/, "")
                if ($0 != "" && $0 != "." && $0 !~ /^\// && $0 !~ /(^|\/)\.\.(\/|$)/) print
                exit
            }
        ' .adr-dir)
        if [ -n "$DECISIONS" ]; then
            DECISIONS_FROM="recorded in .adr-dir"
            return
        fi
    fi
    for DECISIONS in docs/decisions docs/adr docs/adrs doc/adr docs/architecture/decisions; do
        if printf '%s\n' "$FILES" | grep -qE "^$DECISIONS/"'[0-9][0-9][0-9][0-9][0-9]?-[^/]*\.md$'; then
            DECISIONS_FROM="it already holds numbered records"
            return
        fi
    done
    DECISIONS=docs/decisions
    DECISIONS_FROM="the default"
}
decisions_dir

# every Markdown file directly inside the decisions directory
records() {
    printf '%s\n' "$FILES" | awk -v dir="$DECISIONS/" '
        index($0, dir) == 1 && substr($0, length(dir) + 1) ~ /^[^\/]+\.md$/
    '
}


check_agents_md() {
    if [ ! -s AGENTS.md ]; then
        fail "AGENTS.md is missing or empty, so every tool that reads it gets no instructions"
        return
    fi

    count=$(lines AGENTS.md)
    size=$(bytes AGENTS.md)
    if [ "$size" -gt "$AGENTS_BYTES" ]; then
        fail "AGENTS.md is $size bytes; keep it under $AGENTS_BYTES, where Antigravity cuts it"
    elif [ "$count" -gt "$AGENTS_LINES" ]; then
        warn "AGENTS.md has $count lines; over $AGENTS_LINES, move detail into docs/"
    else
        pass "AGENTS.md: $count lines, $size bytes"
    fi

    [ "$(head -n 1 AGENTS.md | tr -d '\r')" = "---" ] && fail "AGENTS.md opens with frontmatter, which tools read as text"
    grep -qE '^ *</?div' AGENTS.md && warn "AGENTS.md holds HTML wrappers, which cost tokens on every request"

    if tr '\r\n' '  ' < AGENTS.md | tr -s ' >' ' ' |
        grep -qF 'DO NOT read all files in `docs/` or `.agents/` upfront'; then
        pass "AGENTS.md tells the assistant not to read docs/ and .agents/ upfront"
    else
        fail "AGENTS.md lacks the sentence: DO NOT read all files in \`docs/\` or \`.agents/\` upfront"
    fi

    awk -v max="$GUARDRAILS" '
        { sub(/\r$/, "") }
        /^## / { inside = ($0 ~ /^## Universal Guardrails[ \t]*$/); if (inside) seen = 1; next }
        inside && (/^ ? ? ?[*+-] / || /^ ? ? ?[0-9]+\. /) { count++ }
        END {
            if (!seen) print "FAIL  AGENTS.md has no \"## Universal Guardrails\" section"
            else if (count > max) print "FAIL  AGENTS.md lists " count " guardrails; the limit is " max
            else print "PASS  AGENTS.md lists " count + 0 " guardrails"
        }
    ' AGENTS.md

    found=$(bare_imports AGENTS.md)
    [ -n "$found" ] && fail "AGENTS.md has an @path outside code on line(s) ${found% }: Claude Code and Copilot CLI load that file into every session"

    for file in AGENTS.md SKILLS.md; do
        [ -f "$file" ] || continue
        spans "$file" | sort -u | while IFS= read -r token; do
            target=${token%%#*}
            case "$target" in
                docs/*'<'* | .agents/*'<'* | docs/*'{'* | .agents/*'{'* | docs/*'*'* | .agents/*'*'*)
                    parent=${target%%[<\{\*]*}
                    parent=${parent%/*}
                    if [ ! -d "$parent" ]; then
                        fail "$file routes to \`$token\`, but $parent/ does not exist"
                        continue
                    fi
                    # a placeholder left in the route fails as template text
                    case "$target" in *'{'*) continue ;; esac
                    # the whole pattern, not only its first folder, names a file
                    pattern=$(printf '%s' "$target" | sed 's/<[^>]*>/*/g')
                    case "$pattern" in */) pattern="$pattern*" ;; esac
                    matched=$(printf '%s\n' "$FILES" | while IFS= read -r candidate; do
                        # each pattern opens with a parenthesis, or the bash
                        # 3.2 of macOS cannot parse the case inside $( )
                        # a * also matches a /, but the row of the back-end
                        # modules is not the row of the routes below them
                        case "$pattern:$candidate" in (*/backend/\*.md:*/backend/routes/*) continue ;; esac
                        case "$candidate" in ($pattern) echo x; break ;; esac
                    done)
                    [ -n "$matched" ] || fail "$file routes to \`$token\`, but no file matches it"
                    ;;
                docs/* | .agents/*)
                    [ -e "$target" ] || fail "$file routes to \`$token\`, which does not exist"
                    ;;
            esac
        done
    done
}


check_pages() {
    pass "decision records are checked in $DECISIONS/ ($DECISIONS_FROM)"
    for page in docs/README.md docs/ARCHITECTURE.md docs/PRODUCT.md "$DECISIONS/README.md"; do
        printf '%s\n' "$FILES" | grep -qxF "$page" || warn "$page does not exist (or differs in case, or is ignored by git)"
    done

    # an archived page is kept for people to look up, so no route leads to
    # it. A route of AGENTS.md with a <name> or a * reaches the pages its
    # whole pattern matches; an index reaches a page it names by its path
    # relative to the index, as a whole name, with %20 for a space.
    routes=$(spans AGENTS.md 2> /dev/null | sed 's/#.*//; s/<[^>]*>/*/g' | grep '^docs/.*\*')
    printf '%s\n' "$FILES" | grep -E '^docs/.*\.md$' | grep -v '^docs/archive/' | while IFS= read -r page; do
        [ -f "$page" ] || continue
        grep -qF -e "$page" AGENTS.md 2> /dev/null && continue
        printf '%s\n' "$routes" | {
            while IFS= read -r route; do
                [ -n "$route" ] || continue
                # the row of the back-end modules does not reach the routes
                case "$route:$page" in */backend/\*.md:*/backend/routes/*) continue ;; esac
                case "$page" in $route) exit 0 ;; esac
            done
            exit 1
        } && continue
        folder=${page%/*}
        reached=
        while :; do
            index="$folder/README.md"
            relative=$(printf '%s' "${page#"$folder/"}" | sed 's/[][\\.*^$+?(){}|]/\\&/g; s/ /( |%20)/g')
            if [ "$index" != "$page" ] && printf '%s\n' "$FILES" | grep -qxF -e "$index" &&
                grep -qE -e "(^|[^A-Za-z0-9_.-])$relative" "$index"; then
                reached=1
                break
            fi
            [ "$folder" = docs ] && break
            folder=${folder%/*}
        done
        [ -n "$reached" ] || warn "$page is reachable neither from AGENTS.md nor from a docs index"
    done

    # a page past PAGE_LINES is split along its parts; the checklists of
    # docs/tasks/ and the decision records grow by design
    printf '%s\n' "$FILES" | grep -E '^docs/.*\.md$' | grep -vE '^docs/(archive|tasks)/' | while IFS= read -r page; do
        [ -f "$page" ] || continue
        case "$page" in "$DECISIONS"/*) continue ;; esac
        count=$(lines "$page")
        [ "$count" -gt "$PAGE_LINES" ] && warn "$page has $count lines; past $PAGE_LINES, split it along its parts"
    done

    # component pages belong to code that is mostly JavaScript or
    # TypeScript: the code of their application when they sit in its
    # folder, else the whole repository. Vendored and built code does not
    # count. A user who answered yes for a mixed repository keeps the WARN,
    # and the report gives that answer as its reason.
    printf '%s\n' "$FILES" | awk -F / '
        $1 == "docs" && $2 == "components" { print "." }
        $1 == "docs" && $2 == "applications" && $4 == "components" && NF > 4 { print $3 }
    ' | sort -u | while IFS= read -r app; do
        sources=$(printf '%s\n' "$FILES" | grep -vE '(^|/)(vendor|dist|build|node_modules)/|\.min\.js$|^docs/')
        if [ "$app" = . ]; then
            where=docs/components/
            fold=docs/ARCHITECTURE.md
        else
            where="docs/applications/$app/components/"
            fold="docs/applications/$app/README.md"
            own=$(printf '%s\n' "$sources" | awk -v app="$app" 'index("/" $0, "/" app "/") > 0')
            [ -n "$own" ] && sources=$own
        fi
        script=$(printf '%s\n' "$sources" | grep -cE '\.(js|jsx|mjs|cjs|ts|tsx)$')
        other=$(printf '%s\n' "$sources" |
            grep -cE '\.(py|go|rs|java|kt|kts|scala|rb|php|cs|fs|c|cc|cpp|cxx|h|hpp|m|mm|swift|dart|ex|exs|erl|hs|lua|pl|r|jl)$')
        if ! printf '%s\n' "$sources" | grep -qE '(^|/)package\.json$'; then
            warn "$where exists, but its code has no package.json; component pages are for JavaScript or TypeScript code"
        elif [ "$script" -le "$other" ]; then
            warn "$where exists, but only $script of $((script + other)) of its source files are JavaScript or TypeScript; fold the pages into $fold"
        fi
    done

    # one application, service, or package has docs/<kind>.md, several
    # have docs/<kind>/, whose README.md routes to each; the database always
    # has its folder. Names are compared without case, as on Windows, by
    # lowering them: the grep of Git for Windows aborts on -i with -F.
    lowered=$(printf '%s\n' "$FILES" | tr 'A-Z' 'a-z')
    for kind in applications services packages database; do
        if printf '%s\n' "$lowered" | grep -qxF -e "docs/$kind.md"; then
            if printf '%s\n' "$lowered" | grep -q "^docs/$kind/"; then
                warn "docs/$kind.md and docs/$kind/ both exist; one of a kind has docs/$kind.md, several have docs/$kind/README.md"
            elif [ "$kind" = database ]; then
                warn "docs/database.md exists; the pages of a database live in docs/database/, with its README.md"
            fi
        fi
        printf '%s\n' "$FILES" | grep -q "^docs/$kind/" || continue
        printf '%s\n' "$FILES" | grep -qxF -e "docs/$kind/README.md" ||
            warn "docs/$kind/ has no README.md to route to its pages"
    done

    # the pages of routes sit in backend/routes/; earlier versions of the
    # command wrote them to a routes/ folder beside backend/
    printf '%s\n' "$FILES" | awk -F / '
        $1 == "docs" && $2 == "routes" && NF > 2 { print "docs" }
        $1 == "docs" && $2 == "applications" && $4 == "routes" && NF > 4 { print "docs/applications/" $3 }
    ' | sort -u | while IFS= read -r base; do
        warn "$base/routes/ exists; the pages of routes live in $base/backend/routes/"
    done

    # each application of several has its own folder and README.md, and so
    # has a database inside it; one application has docs/applications.md
    apps=$(printf '%s\n' "$FILES" | awk -F / '$1 == "docs" && $2 == "applications" && NF > 3 { print $3 }' | sort -u)
    if [ -n "$apps" ]; then
        [ "$(printf '%s\n' "$apps" | grep -c .)" -eq 1 ] &&
            warn "docs/applications/ holds one application; one application has docs/applications.md, and its pages sit at the root of docs/"
        printf '%s\n' "$apps" | while IFS= read -r app; do
            for folder in "docs/applications/$app" "docs/applications/$app/database"; do
                printf '%s\n' "$FILES" | grep -qF -e "$folder/" || continue
                printf '%s\n' "$FILES" | grep -qxF -e "$folder/README.md" ||
                    warn "$folder/ has no README.md to route to its pages"
            done
        done
    fi

    # earlier versions of the command wrote component pages straight into
    # docs/; the component template is the only one with this heading
    printf '%s\n' "$FILES" | grep -E '^docs/.*\.md$' |
        grep -vE '^docs/(archive|decisions)/|^docs/(applications/[^/]+/)?components/' |
        while IFS= read -r page; do
            [ -f "$page" ] || continue
            case "$page" in "$DECISIONS"/*) continue ;; esac
            prose "$page" | grep -qE "^[0-9]+$(printf '\t')## Pitfalls And Limits" || continue
            case "$page" in
                docs/applications/*/*)
                    app=${page#docs/applications/}
                    app=${app%%/*}
                    warn "$page looks like a component page; move it into docs/applications/$app/components/, or fold it into docs/applications/$app/README.md"
                    ;;
                *) warn "$page looks like a component page; move it into docs/components/, or fold it into docs/ARCHITECTURE.md" ;;
            esac
        done

    # a record is XXXXX-imperative-title.md; renaming one needs the user's
    # approval, so a dated or a four-digit name of an earlier run only warns
    records | while IFS= read -r page; do
        case "${page##*/}" in
            README.md) ;;
            [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-*.md)
                warn "$page carries a date; a record is named XXXXX-imperative-title.md"
                ;;
            [0-9][0-9][0-9][0-9][0-9]-*[!a-z0-9.-]*.md | [0-9][0-9][0-9][0-9][0-9]-[!a-z]*.md)
                warn "$page has a title that is not lowercase kebab-case starting with its verb"
                ;;
            [0-9][0-9][0-9][0-9][0-9]-*.md) ;;
            [0-9][0-9][0-9][0-9]-*.md)
                warn "$page has a four-digit number; a record is named XXXXX-imperative-title.md"
                ;;
            *) fail "$page is not named XXXXX-imperative-title.md" ;;
        esac
    done

    # a dated name also starts with four digits, so it is left out of the
    # count; 0007 and 00007 are the same number, so the zeros are dropped
    records | while IFS= read -r page; do
        page=${page##*/}
        case "$page" in
            [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-*) ;;
            [0-9][0-9][0-9][0-9][0-9]-*.md | [0-9][0-9][0-9][0-9]-*.md) printf '%s\n' "${page%%-*}" ;;
        esac
    done |
        sed 's/^0*\([0-9]\)/\1/' | sort | uniq -d |
        while IFS= read -r number; do
            fail "$DECISIONS/ holds more than one record numbered $(printf '%05d' "$number")"
        done
}


# a checklist under docs/tasks/ groups its items under dated headings,
# newest first; each item opens with its criticality, and the items of
# a date run from [RED] to [YELLOW] to [GREEN]. Template text is left
# to check_placeholders, which fails it.
check_checklists() {
    printf '%s\n' "$FILES" | grep -E '^docs/tasks/(pending|gaps|risks|deferred)\.md$' | while IFS= read -r page; do
        [ -f "$page" ] || continue
        awk -v page="$page" '
            BEGIN { name[1] = "[RED]"; name[2] = "[YELLOW]"; name[3] = "[GREEN]" }
            { sub(/\r$/, "") }
            /^[ \t]*(```|~~~)/ { fence = !fence; next }
            fence { next }
            /^## / {
                heading = $0
                sub(/^##[ \t]+/, "", heading)
                sub(/[ \t]+$/, "", heading)
                rank = 0
                if (heading ~ /\{/) { dated = 1; next }
                dated = (heading ~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$/)
                if (!dated) print "WARN  " page ":" FNR " has a heading that is not a date; each group of items is headed ## YYYY-MM-DD"
                else if (last != "" && heading >= last) print "WARN  " page ":" FNR " lists " heading " below " last "; the newest date comes first, each date once"
                if (dated) last = heading
                next
            }
            /^ ? ? ?[*+-] \[[ xX]\] / {
                item = $0
                sub(/^ ? ? ?[*+-] \[[ xX]\] /, "", item)
                if (item ~ /^(\*\*)?\[RED\/YELLOW\/GREEN\]/) next
                level = 0
                if (item ~ /^(\*\*)?\[RED\]/) level = 1
                else if (item ~ /^(\*\*)?\[YELLOW\]/) level = 2
                else if (item ~ /^(\*\*)?\[GREEN\]/) level = 3
                if (!dated) print "WARN  " page ":" FNR " has an item outside a dated group"
                if (!level) print "WARN  " page ":" FNR " has an item without [RED], [YELLOW], or [GREEN]"
                else if (level < rank) print "WARN  " page ":" FNR " lists " name[level] " below " name[rank] " in its date; the order is [RED], [YELLOW], [GREEN]"
                else rank = level
            }
        ' "$page"
    done
}


check_skills() {
    if ! printf '%s\n' "$FILES" | grep -qE '^\.agents/skills/'; then
        fail ".agents/skills/ holds no file git can track; add .agents/skills/.gitkeep"
    fi

    printf '%s\n' "$FILES" | grep -E '(^|/)\.agents/skills/[^/]+\.md$' | while IFS= read -r file; do
        fail "$file sits at the root of the skills folder, where OpenCode loads it as a skill"
    done

    printf '%s\n' "$FILES" | grep -E '(^|/)\.agents/skills/[^/]+/.+/SKILL\.md$' | while IFS= read -r file; do
        warn "$file is nested too deep; Antigravity reads one level, skills/<name>/SKILL.md"
    done

    shared_skills | while IFS= read -r file; do
        [ -f "$file" ] || continue
        folder=${file%/SKILL.md}
        folder=${folder##*/}
        name=$(field "$file" name)
        text=$(field "$file" description)
        extra=$(frontmatter "$file" | awk -F '\t' '
            $1 !~ /^(name|description|license|compatibility|metadata|allowed-tools)$/ { printf "%s ", $1 }
        ')
        if [ -z "$name" ] || [ -z "$text" ]; then
            fail "$file needs frontmatter with a name and a description"
        elif [ "$name" != "$folder" ]; then
            fail "$file is named '$name', but its folder is '$folder'"
        elif ! printf '%s' "$name" | grep -qE '^[a-z0-9]+(-[a-z0-9]+)*$' || [ "${#name}" -gt 64 ]; then
            fail "$file: the name takes lower-case letters, digits and single hyphens, at most 64"
        elif [ "${#text}" -gt 1024 ]; then
            fail "$file: the description has ${#text} characters; the standard allows 1024"
        elif [ -n "$extra" ]; then
            warn "$file carries vendor keys (${extra% }); move them to the vendor's pointer file"
        else
            pass "skill $file"
        fi
        registered "$file" || fail "$file has no registry row in AGENTS.md or SKILLS.md"
    done
}


check_agents() {
    if ! printf '%s\n' "$FILES" | grep -qE '^\.agents/agents/'; then
        fail ".agents/agents/ holds no file git can track; add .agents/agents/.gitkeep"
    fi

    shared_agents | while IFS= read -r file; do
        [ -f "$file" ] || continue
        stem=${file##*/}
        stem=${stem%.md}
        name=$(field "$file" name)
        text=$(field "$file" description)
        extra=$(frontmatter "$file" | awk -F '\t' '
            $1 == "model" && $2 == "inherit" { next }
            $1 !~ /^(name|description)$/ { printf "%s ", $1 }
        ')
        if [ -z "$name" ] || [ -z "$text" ]; then
            fail "$file needs frontmatter with a name and a description (Antigravity loads every .md file here)"
        elif [ "$name" != "$stem" ]; then
            fail "$file is named '$name' in its frontmatter"
        elif [ -n "$extra" ]; then
            fail "$file carries vendor keys (${extra% }); Antigravity can hang on a tool name it does not know, so move them to the vendor's pointer file"
        else
            pass "agent $file"
        fi
        registered "$file" || fail "$file has no registry row in AGENTS.md or SKILLS.md"
    done
}


check_registry() {
    rows=$({ shared_skills; shared_agents; } | grep -c .)
    if [ -f SKILLS.md ]; then
        grep -qF 'SKILLS.md' AGENTS.md 2> /dev/null || fail "SKILLS.md exists, but AGENTS.md never points at it"
    elif [ "$rows" -gt "$REGISTRY_ROWS" ]; then
        warn "the registry has $rows rows; past $REGISTRY_ROWS it moves to SKILLS.md"
    fi
    if [ -f SKILL.md ] && [ -z "$(field SKILL.md name)" ]; then
        warn "the root SKILL.md has no frontmatter, so skill installers read it as a broken skill; rename it to SKILLS.md"
    fi
}


# entry <vendor> <file>: the size and the delegation of one entry point
entry() {
    if [ ! -f "$2" ]; then
        wants "$1" && fail "$2 is missing"
        return
    fi
    count=$(lines "$2")
    problem=
    [ "$count" -gt "$ENTRY_LINES" ] && problem="has $count lines (under 15 allowed)"
    if [ "$1" = copilot ]; then
        grep -qF 'AGENTS.md' "$2" || problem="${problem:+$problem, }does not name AGENTS.md"
        [ -n "$(bare_imports "$2")" ] && problem="${problem:+$problem, }holds an @path, which Copilot CLI inlines a second time"
    else
        imports_agents "$2" || problem="${problem:+$problem, }has no line that is exactly @AGENTS.md (or @./AGENTS.md)"
    fi
    if [ -n "$problem" ]; then
        fail "$2 $problem"
    else
        pass "$2: $count lines, delegates to AGENTS.md"
    fi
}


check_entries() {
    entry claude CLAUDE.md
    entry gemini GEMINI.md
    entry copilot .github/copilot-instructions.md

    if [ ! -f CLAUDE.md ] && [ -d .claude ]; then
        warn "there is a .claude/ folder but no CLAUDE.md; Claude Code reads AGENTS.md on its own only in some versions and sessions"
    fi
    [ -e AGENTS.override.md ] && fail "AGENTS.override.md replaces AGENTS.md for Codex"
    for file in .agents/AGENTS.md .agents/GEMINI.md .claude/CLAUDE.md .claude/AGENTS.md; do
        [ -e "$file" ] && warn "$file is loaded beside AGENTS.md; merge it and remove it"
    done
    if [ -f GEMINI.md ] && grep -qsF 'AGENTS.md' .gemini/settings.json; then
        warn ".gemini/settings.json also names AGENTS.md, so Gemini CLI loads it twice"
    fi
    for file in opencode.json opencode.jsonc .opencode/opencode.json .opencode/opencode.jsonc; do
        [ -f "$file" ] && grep -q '"docs/' "$file" &&
            warn "$file loads docs/ through \"instructions\" in every session; route to pages instead"
    done
}


# link_state <path> <target>: what a vendor folder is on disk and in git.
# Prints nothing for a healthy pointer folder, a verdict otherwise.
link_state() {
    set -- "$1" "$2" $(indexed "$1")
    mode=${3:-}
    if [ "$mode" = 120000 ]; then
        stored=$(git cat-file blob "$4" && printf x)
        if [ "$stored" != "$2x" ]; then
            fail "$1 is a tracked link whose stored target is not exactly '$2' (a trailing newline breaks it on Linux and macOS)"
        fi
        if [ -L "$1" ]; then
            if [ "$(readlink "$1")" = "$2" ]; then
                [ -d "$1/" ] && pass "$1 -> $2" || fail "$1 -> $2 does not resolve"
            else
                fail "DANGER: $1 is a junction or another link over a tracked symlink; git reset, stash, checkout and branch switches empty its target. Remove it with cmd: rmdir (never a recursive delete)"
            fi
        elif [ -d "$1" ]; then
            fail "$1 is a real directory where git tracks a symlink; committing now replaces the link by copies"
        elif [ -f "$1" ]; then
            fail "$1 was checked out as a text file, so Claude Code sees nothing here; use links=pointer, or enable Developer Mode and core.symlinks on this machine"
        else
            fail "$1 is tracked as a symlink but missing on disk; committing with -a would delete it"
        fi
    elif [ -L "$1" ]; then
        if [ "$(readlink "$1")" != "$2" ]; then
            git check-ignore -q -- "$1" &&
                warn "$1 is a per-machine link that git ignores; every other clone lacks it" ||
                fail "$1 is an untracked junction or link; git add would commit copies of $2"
        else
            warn "$1 is a symlink git does not track yet"
        fi
    elif [ ! -d "$1" ]; then
        printf 'ABSENT\n'
    fi
}


# pointer <kind> <shared file> <pointer file>
pointer() {
    if [ ! -f "$3" ]; then
        fail "$3 is missing, so Claude Code cannot find the $1 $2"
        return
    fi
    if [ "$(field "$3" name)" != "$(field "$2" name)" ] ||
        [ "$(field "$3" description)" != "$(field "$2" description)" ]; then
        fail "$3 and $2 differ in name or description"
    elif ! grep -qF "$2" "$3"; then
        fail "$3 does not point at $2"
    elif [ "$1" = agent ] && [ -n "$(field "$3" tools)" ] && ! field "$3" tools | grep -q 'Read'; then
        fail "$3 limits tools without Read, so the agent cannot open $2"
    elif [ "$(lines "$3")" -gt "$POINTER_LINES" ]; then
        warn "$3 has $(lines "$3") lines; a pointer holds frontmatter and one directive"
    else
        pass "$3 -> $2"
    fi
}


check_claude_folder() {
    [ -e CLAUDE.md ] || [ -d .claude ] || wants claude || return

    # every directory that holds a .agents/ folder, the repository root first
    { printf '\n'; { shared_skills; shared_agents; } | sed 's|\.agents/.*$||'; } | sort -u | while IFS= read -r prefix; do
        for kind in skills agents; do
            path="${prefix}.claude/$kind"
            state=$(link_state "$path" "../.agents/$kind")
            case "$state" in
                '' | ABSENT) ;;   # a pointer folder, or none at all: check every pointer
                *) printf '%s\n' "$state"; continue ;;
            esac
            if [ "$kind" = skills ]; then
                shared_skills | while IFS= read -r file; do
                    [ "${file%%.agents/*}" = "$prefix" ] || continue
                    name=${file%/SKILL.md}
                    pointer skill "$file" "$path/${name##*/}/SKILL.md"
                done
            else
                shared_agents | while IFS= read -r file; do
                    [ "${file%%.agents/*}" = "$prefix" ] || continue
                    pointer agent "$file" "$path/${file##*/}"
                done
            fi
        done
    done

    printf '%s\n' "$FILES" | grep -E '(^|/)\.claude/(skills/[^/]+/SKILL|agents/[^/]+)\.md$' | while IFS= read -r file; do
        [ -f "$file" ] || continue
        spans "$file" | grep -E '(^|/)\.agents/(skills|agents)/.+\.md$' | while IFS= read -r target; do
            [ -f "$target" ] || fail "$file points at $target, which does not exist"
        done
    done
}


check_links() {
    printf '%s\n' "$FILES" | awk '
        function decode(text,   out, at, hex, code) {
            out = ""
            while ((at = index(text, "%")) > 0) {
                hex = toupper(substr(text, at + 1, 2))
                if (hex ~ /^[0-9A-F][0-9A-F]$/) {
                    code = (index("0123456789ABCDEF", substr(hex, 1, 1)) - 1) * 16
                    code += index("0123456789ABCDEF", substr(hex, 2, 1)) - 1
                    out = out substr(text, 1, at - 1) sprintf("%c", code)
                    text = substr(text, at + 3)
                } else {
                    out = out substr(text, 1, at)
                    text = substr(text, at + 1)
                }
            }
            return out text
        }
        function resolve(path,   total, part, i, depth, out) {
            total = split(path, part, "/")
            depth = 0
            for (i = 1; i <= total; i++) {
                if (part[i] == "" || part[i] == ".") continue
                if (part[i] == "..") {
                    if (depth == 0) return "outside"
                    depth--
                    continue
                }
                stack[++depth] = part[i]
            }
            out = ""
            for (i = 1; i <= depth; i++) out = out (i > 1 ? "/" : "") stack[i]
            return out
        }
        function look(file, line, target,   base, path) {
            if (target ~ /^</) { sub(/^</, "", target); sub(/>.*$/, "", target) }
            else sub(/[ \t].*$/, "", target)
            sub(/[#?].*$/, "", target)
            if (target == "" || target ~ /^[A-Za-z][A-Za-z0-9+.-]*:/ || target ~ /^\/\//) return
            target = decode(target)
            base = file
            if (!sub(/\/[^\/]*$/, "/", base)) base = ""
            path = resolve(target ~ /^\// ? target : base target)
            if (path == "" || path == "outside" || path in known) return
            if (file ~ /^docs\/archive\//) print "ARCHIVED\t" file ":" line "\t" path
            else if (tolower(path) in lower) print "FAIL  " file ":" line " links to " path ", but git has " lower[tolower(path)]
            else print "MISSING\t" file ":" line "\t" path
        }
        {
            known[$0] = 1
            lower[tolower($0)] = $0
            folder = $0
            while (sub(/\/[^\/]*$/, "", folder)) { known[folder] = 1; lower[tolower(folder)] = folder }
            if ($0 ~ /^(AGENTS|SKILLS|CLAUDE|GEMINI|README)\.md$/ || $0 == ".github/copilot-instructions.md" ||
                $0 ~ /^docs\/.*\.md$/ || $0 ~ /(^|\/)\.agents\/.*\.md$/) scope[++files] = $0
        }
        END {
            for (n = 1; n <= files; n++) {
                fence = 0
                line = 0
                while ((getline text < scope[n]) > 0) {
                    line++
                    sub(/\r$/, "", text)
                    if (text ~ /^[ \t]*(```|~~~)/) { fence = !fence; continue }
                    if (fence) continue
                    gsub(/``[^`]*``/, "", text)
                    gsub(/`[^`]*`/, "", text)
                    # a target in angle brackets, [v2](<web (v2)/README.md>),
                    # may hold a parenthesis; the earlier link is read first
                    while (1) {
                        angled = match(text, /\]\(<[^>]*>[^)]*\)/)
                        at = RSTART
                        size = RLENGTH
                        plain = match(text, /\]\([^)]*\)/)
                        if (!angled && !plain) break
                        if (!angled || (plain && RSTART < at)) { at = RSTART; size = RLENGTH }
                        look(scope[n], line, substr(text, at + 2, size - 3))
                        text = substr(text, at + size)
                    }
                }
                close(scope[n])
            }
            print "PASS  links: read " files + 0 " Markdown files"
        }
    ' | while IFS='	' read -r verdict where path; do
        case "$verdict" in
            MISSING) [ -e "$path" ] || fail "$where links to $path, which does not exist" ;;
            ARCHIVED) [ -e "$path" ] || warn "$where (archived) links to $path, which does not exist; re-point it if the move broke it" ;;
            *) printf '%s\n' "$verdict" ;;
        esac
    done
}


check_duplicates() {
    printf '%s\n' "$FILES" | awk -v least="$DUPLICATE_CHARS" '
        function keep(   key) {
            if (length(text) >= least) {
                key = tolower(text)
                gsub(/[`*_]/, "", key)
                if (key in first && first[key] != file) {
                    print "WARN  the same paragraph is in " first[key] ":" place[key] " and " file ":" start
                } else if (!(key in first)) {
                    first[key] = file
                    place[key] = start
                }
            }
            text = ""
        }
        $0 ~ /^docs\/archive\// { next }
        $0 ~ /^(AGENTS|SKILLS|CLAUDE|GEMINI|README|CONTRIBUTING)\.md$/ || $0 == ".github/copilot-instructions.md" ||
        $0 ~ /^docs\/.*\.md$/ || $0 ~ /(^|\/)\.(agents|claude)\/.*\.md$/ || $0 ~ /\/README\.md$/ { scope[++files] = $0 }
        END {
            for (n = 1; n <= files; n++) {
                file = scope[n]
                line = 0
                fence = 0
                head = 0
                text = ""
                while ((getline row < file) > 0) {
                    line++
                    sub(/\r$/, "", row)
                    if (line == 1 && row == "---") { head = 1; continue }
                    if (head) { if (row == "---") head = 0; continue }
                    if (row ~ /^[ \t]*(```|~~~)/) { keep(); fence = !fence; continue }
                    if (fence) continue
                    if (row ~ /^[ \t]*$/ || row ~ /^[ \t]*[|#<>]/) { keep(); continue }
                    if (row ~ /^[ \t]*([*+-]|[0-9]+\.) /) { keep(); sub(/^[ \t]*([*+-]|[0-9]+\.) (\[[ xX]\] )?/, "", row) }
                    gsub(/^[ \t]+|[ \t]+$/, "", row)
                    gsub(/[ \t]+/, " ", row)
                    if (text == "") start = line
                    text = (text == "" ? row : text " " row)
                }
                keep()
                close(file)
            }
        }
    '
}


check_placeholders() {
    {
        printf '%s\n' "$FILES" |
            grep -E '^(AGENTS|SKILLS|CLAUDE|GEMINI)\.md$|^\.github/copilot-instructions\.md$|^docs/.*\.md$|(^|/)\.(agents|claude)/(skills/[^/]+/SKILL|agents/[^/]+)\.md$'
        records
    } | sort -u |
        while IFS= read -r file; do
            [ -f "$file" ] || continue
            # a root file routes, so a placeholder there counts even in code
            case "$file" in */*) strict=0 ;; *) strict=1 ;; esac
            case "$file" in docs/*) page=1 ;; *) page=0 ;; esac
            # decision records come from the make-adr templates, which mark
            # template text with [...], a bare { ... } block, and *(...)* notes
            case "$file" in "$DECISIONS"/*) adr=1 ;; *) adr=0 ;; esac
            # a one-word placeholder is found by its word, so a new one in a
            # template needs its word in the lists below
            found=$(awk -v strict="$strict" -v page="$page" -v adr="$adr" '
                function flag(at) { hit[at] = 1 }
                { sub(/\r$/, "") }
                /^[ \t]*(```|~~~)/ { fence = !fence; pending = 0; next }
                fence {
                    # a fenced line that holds nothing but a placeholder; on
                    # a page, a lone {Word} is code, such as JSX, so a page
                    # placeholder needs a space, and an agent file may hold
                    # one as a list item
                    if (/^[ \t]*\$ \{[^{}]+\}[ \t]*$/ || /\{what lives there\}/ ||
                        (page ? /^[ \t]*\{[A-Z][^{}]* [^{}]*\}:?[ \t]*$/ : /^[ \t]*([*+-] )?\{[A-Za-z][^{}]*\}:?[ \t]*$/)) flag(FNR)
                    next
                }
                /^\}\}$/ { flag(FNR); next }
                {
                    # a skill may name the marker in a code span to document
                    # it; a root file counts it even there
                    bare = $0
                    if (!strict) {
                        gsub(/``[^`]*``/, "", bare)
                        gsub(/`[^`]*`/, "", bare)
                    }
                    if (bare ~ /\{\{ OPTIONAL/) { flag(FNR); next }
                }
                adr && (/^[ \t]*[{}][ \t]*$/ || /^\*\(/ ||
                    /Imperative Short Title|GIT Author Name/ ||
                    /\[(e\.g\.|Option [0-9X]|Describe a|One-sentence|Strength Tied|Weakness Tied|YYYY-MM-DD|PROPOSED [|]|Short paragraph|concise summary|Where this|How existing|How we will|Condition that|Two to Five|ADR-XXXXX,|\.\.\.)/) {
                    flag(FNR); next
                }
                strict && /\{(command|skill|role|component|group|name|page|path|source|link|code path|code dir)\}/ { flag(FNR); next }
                page && (/`\{(code path|code dir|command|path)\}`/ || /`\{file\}:\{line\}`/) { flag(FNR) }
                {
                    gsub(/``[^`]*``/, "")
                    gsub(/`[^`]*`/, "")
                    # a placeholder wrapped over lines closes on a later one
                    if (pending && /\}/) { flag(pending); pending = 0 }
                    if (/^[ \t]*$/) pending = 0
                    # a {word} right after / or $ is a route parameter or an
                    # interpolation, such as /users/{name}, never a placeholder
                    if (/(^|[^\/$])\{[A-Z][A-Za-z-]*([ ,:;][^{}]*)?\}/ || /\{[a-z]+ [^{}]*\}/ ||
                        /(^|[^\/$])\{(command|skill|role|component|group|name|page|path|source|link|version|anchor|file|line|number|phrase|key|value|model|color)\}/) flag(FNR)
                    # a checklist item keeps one word of its criticality
                    if (page && /\[RED\/YELLOW\/GREEN\]/) flag(FNR)
                    if (/\{[A-Z][^{}]*$/ || /\{[a-z]+ [^{}]*$/) pending = FNR
                }
                END { for (at = 1; at <= NR; at++) if (at in hit) printf "%s ", at }
            ' "$file")
            [ -n "$found" ] && fail "$file still holds template text on line(s) ${found% }"
        done
}


check_repository() {
    for path in AGENTS.md SKILLS.md CLAUDE.md GEMINI.md .github/copilot-instructions.md .agents/skills \
        .agents/agents .claude/skills .claude/agents docs docs/README.md "$DECISIONS" docs/tasks; do
        if [ -e "$path" ] && git check-ignore -q -- "$path"; then
            fail "$path is ignored by git: $(git check-ignore -v -- "$path" | awk -F '\t' 'NR == 1 { print $1 }')"
        fi
    done

    # docs/adr or docs/adrs is no old location when it is the decisions
    # directory the repository records or already uses
    for path in .claude/docs .cursorrules .windsurfrules .clinerules AGENT.md docs/adr docs/adrs docs/PRD.md \
        docs/tasks.md docs/tasks/tasks.md docs/gaps-and-risks.md; do
        [ "$path" = "$DECISIONS" ] && continue
        printf '%s\n' "$FILES" | grep -qE "^$(printf '%s' "$path" | sed 's/\./\\./g')(/|$)" &&
            warn "$path is an old location; its content belongs in the layout"
    done

    printf '%s\n' "$FILES" | awk '
        { key = tolower($0); if (key in seen) print "FAIL  " seen[key] " and " $0 " differ only in case, which breaks Windows and macOS"; seen[key] = $0 }
    '
}


report=$(
    check_agents_md
    check_registry
    check_skills
    check_agents
    check_entries
    check_claude_folder
    check_pages
    check_checklists
    check_links
    check_duplicates
    check_placeholders
    check_repository
)
printf '%s\n' "$report"
failures=$(printf '%s\n' "$report" | grep -c '^FAIL')
warnings=$(printf '%s\n' "$report" | grep -c '^WARN')
printf '\n%s failure(s), %s warning(s) in %s\n' "$failures" "$warnings" "$root"
[ "$failures" -eq 0 ]
