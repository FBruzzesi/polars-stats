"""Cut a polars-stats release: three commands, with a review and a merge on GitHub in between.

```terminal
uv run --group tools -m tools.release prepare minor  # gate, draw check, notes, release PR
# review the notes in the PR description, then merge the PR
uv run --group tools -m tools.release publish        # tag the merge commit, watch the PyPI upload
uv run --group tools -m tools.release verify         # check PyPI, then create the GitHub Release
```

`prepare major|minor|patch` checks out `origin/main` into a temporary worktree, so your working tree is
never touched, and runs what CI runs there: the wheel build, prek, rustfmt, clippy, the three type
checkers, the test suite on both query engines and the strict docs build. The release PR skips its own CI on the
`bump-version` branch, so this gate is the only check before the tag. Next it compares every
distribution's seeded draws with the previous release on PyPI. A changed draw is a breaking change, so
`prepare` stops unless you pass `--allow-draw-changes`. Last, it opens `$VISUAL` or `$EDITOR` on the
release notes, asks before pushing, and opens the release PR with the notes as its description.

`publish` runs only once the release PR is merged, and only if nothing else landed on `main` between
`prepare` and the merge: otherwise the tag would carry code the gate never saw. It asks before tagging the
merge commit, because the tag triggers the "Publish to PyPI" workflow, then follows that run, which tests
the tag again.

`verify` waits until PyPI serves the version, checks a wheel's build attestation, installs the release in
an isolated environment outside the checkout, and evaluates one CDF there. Then it creates the GitHub
Release: the PR description first, GitHub's generated list of pull requests below it. Edit the notes in
the PR description until this step runs.

Every command checks what has already happened before acting, so rerunning one is safe. `prepare` keeps
the notes in a temporary file until the PR is open and reopens them on the next run.

Needs Python 3.11 or newer, `git`, an authenticated `gh`, `uv`, `cargo` with a nightly `rustfmt`, and `npx`
for the talk decks.
"""

# ruff: noqa: S603, S607 - a CLI that prints and runs git, gh, uv and cargo from PATH

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from http import HTTPStatus
from pathlib import Path
from typing import Literal, NamedTuple, NoReturn, TypedDict

import tomllib
from cyclopts import App
from rich.console import Console
from rich.markup import escape

Bump = Literal["major", "minor", "patch"]


class _Commit(TypedDict):
    oid: str


class _PullRequest(TypedDict):
    number: int
    headRefOid: str
    title: str
    state: str
    body: str
    url: str
    mergeCommit: _Commit | None


class _WorkflowRun(TypedDict):
    databaseId: int
    headBranch: str


class _PypiFile(TypedDict):
    filename: str
    url: str
    packagetype: str


class _DrawDiff(NamedTuple):
    changed: list[str]
    unreleased: list[str]


ROOT = Path(__file__).resolve().parents[1]
REPO = "FBruzzesi/polars-stats"
PACKAGE = "polars-stats"
BRANCH = "bump-version"
"""The pull request workflow skips its build and test jobs on exactly this branch name."""
PUBLISH_WORKFLOW = "Publish to PyPI"

_POLL_SECONDS = 10
_RUN_APPEAR_TIMEOUT = 120
_PYPI_TIMEOUT = 900

_EXAMPLE_PARAMS_SCRIPT = """
import json, sys
checkout = sys.path.pop(0)
import polars_stats  # the installed wheel: the checkout's source tree has no compiled extension
sys.path.insert(0, checkout)
from tests._registry import ALL_SPECS
print(json.dumps([
    {"cls": spec.cls.__name__, "kwargs": {p.name: p.cast(v) for p, v in spec.pairs()}}
    for spec in ALL_SPECS
]))
"""

_SEEDED_DRAWS_SCRIPT = """
import json, sys
sys.path.pop(0)
import polars as pl
import polars_stats as ps
out = {}
for entry in json.load(sys.stdin):
    cls = getattr(ps, entry["cls"], None)
    if cls is None:
        continue
    try:
        dist = cls(**entry["kwargs"])
        frame = pl.DataFrame({"row": range(16)}).with_columns(
            one=dist.sample(seed=42), many=dist.samples(3, seed=42)
        )
        out[entry["cls"]] = repr(frame.drop("row").to_dicts())
    except Exception as exc:
        out[entry["cls"]] = f"error: {exc!r}"
print(json.dumps(out))
"""
"""`repr` round-trips a float exactly, so equal strings mean bit-identical draws. A distribution that cannot
be built or sampled from the current example parameters (a renamed argument, say) counts as changed."""

_CLEAN_ROOM_SCRIPT = """
import polars as pl, polars_stats as ps
print(pl.DataFrame({'x': [1.96]}).select(ps.Normal(mu=0.0, sigma=1.0).cdf('x')).item())
"""
"""A frame, not `pl.select(expr)`: with no input frame the scalar coercion's `pl.len()` is `0`."""
_CLEAN_ROOM_EXPECTED = "0.975002"

console = Console()
app = App(name="release", help="Cut a polars-stats release: prepare, then publish, then verify.")


def _fail(message: str) -> NoReturn:
    console.print(f"[bold red]error:[/] {escape(message)}")
    raise SystemExit(1)


_DROPPED_ENV_VARS = frozenset({"POLARS_ENGINE_AFFINITY", "VIRTUAL_ENV"})
"""The shell's engine choice stays out of the gate. `VIRTUAL_ENV` from the `uv run` that launched this
script would make `uv pip install` in the worktree install into the checkout's environment."""


def _child_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in _DROPPED_ENV_VARS}


def _capture(*args: str, cwd: Path = ROOT, stdin: str | None = None) -> str:
    result = subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True, env=_child_env(), check=False)
    if result.returncode != 0:
        _fail(f"`{shlex.join(args)}` failed:\n{result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip()


def _stream(*args: str, cwd: Path = ROOT, extra_env: dict[str, str] | None = None) -> None:
    console.print(f"[dim]$ {shlex.join(args)}[/]")
    if subprocess.run(args, cwd=cwd, env=_child_env() | (extra_env or {}), check=False).returncode != 0:
        _fail(f"`{shlex.join(args)}` failed")


def _confirm(question: str) -> bool:
    return input(f"{question} [y/N] ").strip().lower() in {"y", "yes"}


def _next_version(version: str, bump: Bump) -> str:
    major, minor, patch = (int(part) for part in version.split("."))
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def _version_on_main() -> str:
    _capture("git", "fetch", "--quiet", "--tags", "origin", "main")
    return tomllib.loads(_capture("git", "show", "origin/main:Cargo.toml"))["package"]["version"]


def _remote_tag_exists(tag: str) -> bool:
    return bool(_capture("git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}"))


def _replace_once(path: Path, old: str, new: str) -> None:
    content = path.read_text()
    if (count := content.count(old)) != 1:
        _fail(f"expected one {old!r} in {path.name}, found {count}")
    path.write_text(content.replace(old, new))


def _release_pr(version: str) -> _PullRequest:
    prs: list[_PullRequest] = json.loads(
        _capture("gh", "pr", "list", "--repo", REPO, "--head", BRANCH, "--state", "all", "--limit", "50",
                 "--json", "number,headRefOid,title,state,body,mergeCommit,url")
    )  # fmt: skip
    matches = [pr for pr in prs if pr["title"] == f"release: v{version}"]
    merged = [pr for pr in matches if pr["state"] == "MERGED"]
    if not (candidates := merged or matches):
        _fail(f"no pull request titled 'release: v{version}'")
    return candidates[0]  # gh lists the newest first


def _run_gate(worktree: Path) -> None:
    dist = worktree / "dist"
    _stream("uvx", "maturin", "build", "--out", str(dist), cwd=worktree)
    _stream("uv", "sync", "--all-groups", "--no-install-project", cwd=worktree)
    wheels = [str(wheel) for wheel in dist.glob("*.whl")]
    _stream("uv", "pip", "install", "--python", str(worktree / ".venv"), *wheels, cwd=worktree)
    _stream("uvx", "prek", "run", "--all-files", cwd=worktree)
    _stream("cargo", "+nightly", "fmt", "--all", "--check", cwd=worktree)
    _stream("cargo", "clippy", "--all-features", "--all-targets", "--", "-D", "warnings", cwd=worktree)
    # No sync, so uv keeps the built wheel instead of reinstalling the project from source.
    no_sync = {"UV_NO_SYNC": "1"}
    _stream("make", "typing", cwd=worktree, extra_env=no_sync)
    for engine in ("in-memory", "streaming"):
        _stream("make", "test", cwd=worktree, extra_env=no_sync | {"POLARS_ENGINE_AFFINITY": engine})
    _stream("make", "docs", cwd=worktree, extra_env=no_sync)


def _compare_draws(worktree: Path, previous: str) -> _DrawDiff:
    example_params = _capture("uv", "run", "--no-sync", "python", "-c", _EXAMPLE_PARAMS_SCRIPT, cwd=worktree)
    current: dict[str, str] = json.loads(
        _capture("uv", "run", "--no-sync", "python", "-c", _SEEDED_DRAWS_SCRIPT, cwd=worktree, stdin=example_params)
    )
    with tempfile.TemporaryDirectory() as scratch:
        # Outside the checkout, so no in-tree extension can shadow the released wheel.
        released: dict[str, str] = json.loads(
            _capture("uv", "run", "--isolated", "--no-project", "--with", f"{PACKAGE}=={previous}",
                     "python", "-c", _SEEDED_DRAWS_SCRIPT, cwd=Path(scratch), stdin=example_params)
        )  # fmt: skip
    return _DrawDiff(
        changed=sorted(name for name, draws in released.items() if current.get(name) != draws),
        unreleased=sorted(set(current) - set(released)),
    )


def _check_draws(worktree: Path, previous: str, *, allow_changes: bool) -> None:
    diff = _compare_draws(worktree, previous)
    if diff.unreleased:
        console.print(f"Not in v{previous}, not compared: {', '.join(diff.unreleased)}")
    if diff.changed:
        console.print(f"[bold yellow]Seeded draws changed:[/] {', '.join(diff.changed)}")
        if not allow_changes:
            _fail("a changed seeded draw is a breaking change; rerun with --allow-draw-changes to release it")
    else:
        console.print("Every seeded draw is bit-identical.")


def _open_release_pr(worktree: Path, previous: str, version: str, notes: str) -> str:
    _capture("git", "switch", "-c", BRANCH, cwd=worktree)
    old_entry = f'name = "{PACKAGE}"\nversion = "{previous}"'
    new_entry = f'name = "{PACKAGE}"\nversion = "{version}"'
    # This package's entry only: `cargo check` or `cargo update` could move other lock lines too.
    _replace_once(worktree / "Cargo.toml", old_entry, new_entry)
    _replace_once(worktree / "Cargo.lock", old_entry, new_entry)
    _capture("cargo", "metadata", "--locked", "--offline", "--format-version", "1", cwd=worktree)
    _capture("git", "add", "Cargo.toml", "Cargo.lock", cwd=worktree)
    staged = _capture("git", "diff", "--cached", "--numstat", cwd=worktree).splitlines()
    if staged != ["1\t1\tCargo.lock", "1\t1\tCargo.toml"]:
        _fail("expected a one-line change in Cargo.toml and Cargo.lock, got:\n" + "\n".join(staged))
    _capture("git", "commit", "--quiet", "-m", f"release: v{version}", cwd=worktree)
    _capture("git", "push", "--quiet", "-u", "origin", BRANCH, cwd=worktree)
    return _capture(
        "gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", BRANCH, "--label", "release",
        "--title", f"release: v{version}", "--body", notes, cwd=worktree,
    )  # fmt: skip


def _edit_notes(path: Path, previous: str) -> str:
    if not path.exists():
        log = _capture("git", "log", "--format=%s", f"v{previous}..origin/main")
        path.write_text(
            "<!--\nThe prose that leads the GitHub Release, above the generated list of pull requests.\n"
            "Breaking changes first. Anything that changes a seeded draw leads. Comments are dropped.\n\n"
            f"Commits since v{previous}:\n{log}\n-->\n"
        )
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "vi"
    subprocess.run([*shlex.split(editor), str(path)], check=True)
    return re.sub(r"<!--.*?-->", "", path.read_text(), flags=re.DOTALL).strip()


@app.command
def prepare(bump: Bump, /, *, allow_draw_changes: bool = False) -> None:
    """Run the release gate, bump the version and open the release pull request.

    Arguments:
        bump: Part of the version to bump.
        allow_draw_changes: Open the PR even when a seeded draw differs from the previous release.
            That is a breaking change, and the notes must lead with it.
    """
    previous = _version_on_main()
    version = _next_version(previous, bump)
    if _remote_tag_exists(f"v{version}"):
        _fail(f"v{version} is already tagged")
    if _capture("git", "branch", "--list", BRANCH):
        _fail(f"a local {BRANCH} branch exists; delete or rename it first")
    if _capture("git", "ls-remote", "--heads", "origin", BRANCH):
        _fail(f"origin has a {BRANCH} branch, left by an open or closed release PR; delete it first")
    notes_path = Path(tempfile.gettempdir()) / f"polars-stats-v{version}-notes.md"
    console.rule(f"v{previous} -> v{version}")

    worktree = Path(tempfile.mkdtemp(prefix="polars-stats-release-"))
    _capture("git", "worktree", "add", "--detach", str(worktree), "origin/main")
    try:
        console.rule("Gate")
        _run_gate(worktree)

        console.rule(f"Seeded draws against v{previous}")
        _check_draws(worktree, previous, allow_changes=allow_draw_changes)

        console.rule("Release notes")
        notes = _edit_notes(notes_path, previous)
        if not notes:
            console.print("No prose: the release will carry only the generated list of pull requests.")
        if not _confirm(f"Push {BRANCH} and open the release PR for v{version}?"):
            console.print("Nothing pushed.")
            return

        pr_url = _open_release_pr(worktree, previous, version, notes)
        notes_path.unlink()
        console.print(f"Opened {pr_url}\nEdit the notes in its description if needed, merge it, then run `publish`.")
    finally:
        _capture("git", "worktree", "remove", "--force", str(worktree))
        subprocess.run(["git", "branch", "-D", BRANCH], cwd=ROOT, capture_output=True, check=False)
        if notes_path.exists():
            console.print(f"The notes are kept in {notes_path}; the next `prepare` reopens them.")


@app.command
def publish() -> None:
    """Tag the merged release commit on `main` and watch the PyPI publish run."""
    version = _version_on_main()
    tag = f"v{version}"
    if _remote_tag_exists(tag):
        _fail(f"{tag} is already tagged; run `verify`")
    pr = _release_pr(version)
    if pr["state"] != "MERGED" or pr["mergeCommit"] is None:
        _fail(f"{pr['url']} is {pr['state']}, not merged")
    commit = pr["mergeCommit"]["oid"]
    if subprocess.run(["git", "merge-base", "--is-ancestor", commit, "origin/main"], cwd=ROOT, check=False).returncode:
        _fail(f"the merge commit {commit} is not on origin/main")
    _capture("git", "fetch", "--quiet", "origin", f"refs/pull/{pr['number']}/head")
    gated = _capture("git", "rev-parse", f"{pr['headRefOid']}^")
    if _capture("git", "rev-parse", f"{commit}^") != gated:
        _fail(
            f"main moved after `prepare` gated {gated[:9]}, so {commit[:9]} carries code the gate never saw: "
            "revert it on main, then rerun `prepare`"
        )

    console.print(_capture("git", "show", "--stat", "--format=%h %s", commit), markup=False)
    if not _confirm(f"Tag {commit[:9]} as {tag} and push it? This publishes to PyPI."):
        console.print("Nothing tagged.")
        return
    _capture("git", "tag", "-a", tag, "-m", f"{PACKAGE} {tag}", commit)
    try:
        _capture("git", "push", "--quiet", "origin", f"refs/tags/{tag}")
    except SystemExit:
        _capture("git", "tag", "--delete", tag)
        raise

    deadline = time.monotonic() + _RUN_APPEAR_TIMEOUT
    while time.monotonic() < deadline:
        runs: list[_WorkflowRun] = json.loads(
            _capture("gh", "run", "list", "--repo", REPO, "--workflow", PUBLISH_WORKFLOW, "--limit", "10",
                     "--json", "databaseId,headBranch")
        )  # fmt: skip
        if run_id := next((run["databaseId"] for run in runs if run["headBranch"] == tag), None):
            _stream("gh", "run", "watch", str(run_id), "--repo", REPO, "--exit-status")
            console.print(f"Published {tag}. Run `verify` once PyPI serves it.")
            return
        time.sleep(_POLL_SECONDS)
    _fail(f"no '{PUBLISH_WORKFLOW}' run appeared for {tag}; check the Actions tab")


@app.command
def verify() -> None:
    """Check the release on PyPI and from a clean room, then create the GitHub Release from the PR's notes."""
    version = _version_on_main()
    tag = f"v{version}"
    url = f"https://pypi.org/pypi/{PACKAGE}/{version}/json"
    deadline = time.monotonic() + _PYPI_TIMEOUT
    while True:
        try:
            with urllib.request.urlopen(url) as response:
                pypi_files: list[_PypiFile] = json.load(response)["urls"]
            break
        except urllib.error.HTTPError as error:
            if error.code != HTTPStatus.NOT_FOUND or time.monotonic() > deadline:
                _fail(f"PyPI does not serve {PACKAGE} {version}: {error}")
            time.sleep(_POLL_SECONDS)
    console.print(f"PyPI serves {PACKAGE} {version}: {len(pypi_files)} files.")

    with tempfile.TemporaryDirectory() as scratch:
        wheel = next((file for file in pypi_files if file["packagetype"] == "bdist_wheel"), None)
        if wheel is None:
            _fail(f"PyPI serves no wheel for {PACKAGE} {version}")
        wheel_path = Path(scratch) / wheel["filename"]
        urllib.request.urlretrieve(wheel["url"], wheel_path)  # noqa: S310 - a PyPI files URL
        _stream("gh", "attestation", "verify", str(wheel_path), "--repo", REPO)
        # Outside the checkout, so the in-tree extension cannot shadow the wheel.
        cdf = _capture("uv", "run", "--isolated", "--no-project", "--no-cache", "--with", f"{PACKAGE}=={version}",
                       "python", "-c", _CLEAN_ROOM_SCRIPT, cwd=Path(scratch))  # fmt: skip
    if not cdf.startswith(_CLEAN_ROOM_EXPECTED):
        _fail(f"clean-room install printed {cdf!r}, expected {_CLEAN_ROOM_EXPECTED}...")
    console.print(f"Clean-room install: Normal(0, 1).cdf(1.96) = {cdf}")

    if subprocess.run(["gh", "release", "view", tag, "--repo", REPO], capture_output=True, check=False).returncode == 0:
        console.print(f"The GitHub Release {tag} already exists.")
        return
    notes = _release_pr(version)["body"].strip()
    release_url = _capture("gh", "release", "create", tag, "--repo", REPO, "--verify-tag", "--title", tag,
                           "--generate-notes", "--notes", notes)  # fmt: skip
    console.print(f"Created {release_url}")


if __name__ == "__main__":
    sys.exit(app())
