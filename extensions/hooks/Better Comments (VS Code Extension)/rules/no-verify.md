<div align = "center">

# The No-Verify Option

</div>

<div align = "justify">

These are the rules of the `--no-verify` option of `push.py`. Read them before you pass it.

## What It Changes

`push.py` commits the proposed template in a temporary clone of the remote, then pushes it to a new branch. Both steps
use your git configuration. With `--no-verify`, and for that run only:

<div align = "center">

| Step | Git Command | Skipped |
| :---: | :---: | --- |
| Commit | `git commit --no-verify --no-gpg-sign` | The `pre-commit` and `commit-msg` hooks, and the signing that `commit.gpgsign` asks for |
| Push | `git push --no-verify` | The `pre-push` hook |

</div>

Everything else stays as it is: the confirmation before the push, the branch, the pull request, your credentials, and
every check of the remote.

## When To Pass It

  * Leave it out by default, so your hooks and your signing apply to the proposal as to any other commit.
  * Pass it for one run when a hook or the signing blocks the proposal for a reason outside it, such as a global hook
    written for another project, or no signing key on this machine.
  * When a hook rejects what the proposal contains, fix the tags in your settings and run `push.py` again instead.
  * A remote that requires signed commits on its default branch cannot merge an unsigned proposal. There, make the
    signing work and run `push.py` again without the option.

## What It Never Does

  * It never changes your git configuration: the next run applies your hooks and your signing again.
  * It never skips a check of the remote, such as a required review or a status check of the pull request.

</div>
