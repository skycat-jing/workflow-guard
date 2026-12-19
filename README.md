# workflow-guard

A dependency-free, conservative static checker for a few high-signal GitHub Actions workflow hazards. It is intended as a fast local review aid, not a complete security audit or YAML parser.

## Checks

- Action references that use a tag or branch instead of a full 40-character commit SHA.
- `actions/checkout` in a workflow that declares `pull_request_target`.
- Secret expressions written directly on a `run:` line.
- Workflow-wide `permissions: write-all`.

The scanner is line-based; it can miss equivalent YAML written in unusual styles and can produce false positives. Review findings in context. It does not execute workflows, contact the network, or print secret values.

## Install and run

```sh
python -m pip install .
workflow-guard
workflow-guard .github/workflows/ci.yml
workflow-guard --json .github/workflows/ci.yml
```

With no paths, it scans `.github/workflows` under the current directory. Exit code is `0` when no findings or read errors occur, `1` when a finding or read error is present. Use `python -m unittest discover -s tests -v` to run the test suite.

## Development

Requires Python 3.10 or newer. Runtime dependencies: none. Tests use only the Python standard library.

## Scope and limitations

This small tool is deliberately not a substitute for GitHub's security guidance, action pinning policy, CodeQL, or a full YAML-aware linter. It only reports the patterns listed above and does not attempt to infer trust boundaries or prove exploitability.
