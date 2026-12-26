"""Bump the version, then commit, tag and push it. Pushing the tag publishes to PyPI.

```terminal
uv run --group tools -m tools.release minor  # or major, patch
```

The script checks out `origin/main` into a temporary worktree, so your working tree is never touched, and
bumps this package's version there: one line in `Cargo.toml`, one in `Cargo.lock`. It commits the bump,
shows it, and asks before going further. On `y` it tags the commit and pushes the `bump-version` branch
and the tag in one atomic push, then opens the release PR and a draft GitHub Release with the generated
list of pull requests.

The tag points at `origin/main` plus the bump commit, and the "Publish to PyPI" workflow tests exactly that
commit before it publishes. Squash-merging the release PR later gives `main` the same content under a new
SHA, so never amend, force-push or re-tag `bump-version`: the tag and the PyPI release use the commit as
pushed.

After the push:

1. Watch the "Publish to PyPI" run: `gh run watch`.
2. Once PyPI serves the version, write the prose that leads the draft GitHub Release, above the generated
   list, and publish it.
3. Squash-merge the release PR.

Anything that fails before the push leaves nothing on GitHub and no local tag: fix the cause and rerun.

Needs Python 3.11 or newer, `git`, an authenticated `gh` and `cargo`.
"""

# ruff: noqa: S603, S607 - a CLI that runs git, gh and cargo from PATH

from __future__ import annotations

import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Literal, NoReturn

import tomllib
from cyclopts import App
from rich.console import Console
from rich.markup import escape

Bump = Literal["major", "minor", "patch"]

ROOT = Path(__file__).resolve().parents[1]
REPO = "FBruzzesi/polars-stats"
PACKAGE = "polars-stats"
BRANCH = "bump-version"
"""The pull request workflow skips its build and test jobs on exactly this branch of this repository."""

console = Console()
app = App(name="release", help="Bump the polars-stats version, tag it and push both.")


def _fail(message: str) -> NoReturn:
    console.print(f"[bold red]error:[/] {escape(message)}")
    raise SystemExit(1)


def _capture(*args: str, cwd: Path = ROOT) -> str:
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        _fail(f"`{shlex.join(args)}` failed:\n{result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip()


def _next_version(version: str, bump: Bump) -> str:
    major, minor, patch = (int(part) for part in version.split("."))
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def _bump_entry(path: Path, old: str, new: str) -> None:
    # This package's entry only: `cargo check` or `cargo update` could move other lock lines too.
    old_entry, new_entry = (f'name = "{PACKAGE}"\nversion = "{v}"\n' for v in (old, new))
    content = path.read_text()
    if (count := content.count(old_entry)) != 1:
        _fail(f"expected one {PACKAGE} {old} entry in {path.name}, found {count}")
    path.write_text(content.replace(old_entry, new_entry))


@app.default
def release(bump: Bump, /) -> None:
    """Bump the version on `bump-version`, tag it, push both and open the release PR.

    Arguments:
        bump: Part of the version to bump.
    """
    _capture("git", "fetch", "--quiet", "origin", "main")
    previous = tomllib.loads(_capture("git", "show", "origin/main:Cargo.toml"))["package"]["version"]
    version = _next_version(previous, bump)
    tag = f"v{version}"
    if _capture("git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}"):
        _fail(f"{tag} is already tagged on origin")
    if _capture("git", "ls-remote", "--heads", "origin", BRANCH):
        _fail(f"origin still has a {BRANCH} branch from an earlier release: merge its PR or delete it first")
    console.rule(f"v{previous} -> {tag}")

    worktree = Path(tempfile.mkdtemp(prefix="polars-stats-release-"))
    _capture("git", "worktree", "add", "--detach", str(worktree), "origin/main")
    try:
        _bump_entry(worktree / "Cargo.toml", previous, version)
        _bump_entry(worktree / "Cargo.lock", previous, version)
        _capture("cargo", "metadata", "--locked", "--offline", "--format-version", "1", cwd=worktree)
        _capture("git", "add", "Cargo.toml", "Cargo.lock", cwd=worktree)
        staged = _capture("git", "diff", "--cached", "--numstat", cwd=worktree).splitlines()
        if staged != ["1\t1\tCargo.lock", "1\t1\tCargo.toml"]:
            _fail("expected a one-line change in Cargo.toml and Cargo.lock, got:\n" + "\n".join(staged))
        _capture("git", "commit", "--quiet", "-m", f"release: {tag}", cwd=worktree)
        console.print(_capture("git", "show", "--stat", "HEAD", cwd=worktree), markup=False)

        answer = input(f"\nTag and push {tag}? This publishes {PACKAGE} to PyPI. [y/N] ")
        if answer.strip().lower() not in {"y", "yes"}:
            console.print("Nothing pushed.")
            return
        _capture("git", "tag", "-a", tag, "-m", f"{PACKAGE} {tag}", cwd=worktree)
        try:
            _capture("git", "push", "--quiet", "--atomic", "origin",
                     f"HEAD:refs/heads/{BRANCH}", f"refs/tags/{tag}", cwd=worktree)  # fmt: skip
        except BaseException:
            subprocess.run(["git", "tag", "--delete", tag], cwd=ROOT, capture_output=True, check=False)
            raise
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(worktree)], cwd=ROOT, check=False)

    pr_url = _capture(
        "gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", BRANCH, "--label", "release",
        "--title", f"release: {tag}",
        "--body", f"The {tag} tag points at this commit. Squash-merge once PyPI serves {version}.",
    )  # fmt: skip
    release_url = _capture(
        "gh", "release", "create", tag, "--repo", REPO, "--draft", "--verify-tag", "--title", tag, "--generate-notes"
    )
    console.print(
        f"Pushed {BRANCH} and {tag}.\nRelease PR: {pr_url}\nDraft release: {release_url}\n"
        "Watch the publish run with `gh run watch`, publish the release once PyPI serves the version, "
        "then squash-merge the PR."
    )


if __name__ == "__main__":
    sys.exit(app())
