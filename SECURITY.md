# Security policy

## Supported versions

Security fixes go into the latest release only. Upgrade to it before reporting, and check whether the problem still
reproduces there.

## Reporting a vulnerability

Do not open a public issue. Report it privately through GitHub instead:
[report a vulnerability](https://github.com/FBruzzesi/polars-stats/security/advisories/new).

Include the `polars-stats` and `polars` versions, the platform, and the smallest snippet that reproduces the problem.

The report stays private until a fix is released. The fix ships with a GitHub security advisory that credits the
reporter, unless they prefer otherwise.

## Scope

In scope:

* Memory unsafety in the compiled extension, or input through the public Python API that crashes the interpreter
  instead of raising an exception.
* A release artifact that does not match the source it claims to be built from.
* A GitHub Actions workflow that can leak credentials or publish code that did not land on `main`.

Out of scope, and welcome as a regular [issue](https://github.com/FBruzzesi/polars-stats/issues):

* Wrong or inaccurate numerical results.
* An error raised on invalid input.
* A vulnerability in a dependency such as `polars` or `statrs` that this package does not make reachable: report it to
  that project.

## Verifying a release

Every wheel and sdist on PyPI is published through Trusted Publishing, with a build-provenance attestation that ties it
to the workflow run and the commit it came from. Check a downloaded file with the GitHub CLI:

```bash
gh attestation verify polars_stats-<version>-<tags>.whl --repo FBruzzesi/polars-stats
```

<!-- throwaway: checks which pull request jobs a markdown-only change starts -->
