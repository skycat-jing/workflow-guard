"""Static checks for common GitHub Actions workflow hazards."""
from __future__ import annotations
import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

@dataclass(frozen=True)
class Finding:
    rule: str
    line: int
    message: str

_ACTION = re.compile(r"^\s*-\s*uses:\s*([\w.-]+/[\w.-]+)@([^\s#]+)", re.IGNORECASE)
_CHECKOUT = re.compile(r"^\s*-\s*uses:\s*actions/checkout(?:@[^\s#]+)?", re.IGNORECASE)

def scan_text(text: str) -> list[Finding]:
    """Inspect workflow text with conservative line-based rules (not a YAML parser)."""
    lines = text.splitlines()
    findings: list[Finding] = []
    privileged_trigger = any(re.match(r"^\s*pull_request_target\s*:", line) for line in lines)
    checkout_lines = [i for i, line in enumerate(lines, 1) if _CHECKOUT.match(line)]
    for number, line in enumerate(lines, 1):
        action = _ACTION.match(line)
        if action and not re.fullmatch(r"[0-9a-fA-F]{40}", action.group(2)):
            findings.append(Finding("unpinned-action", number, "Pin actions to a full 40-character commit SHA."))
        if privileged_trigger and number in checkout_lines:
            findings.append(Finding("privileged-checkout", number, "Review checkout in a pull_request_target workflow."))
        if re.search(r"\brun\s*:", line) and "${{" in line and "secrets." in line:
            findings.append(Finding("secret-interpolation", number, "Avoid interpolating secrets directly into run commands."))
        if re.match(r"^\s*permissions\s*:\s*write-all\s*$", line):
            findings.append(Finding("write-all", number, "Prefer least-privilege explicit workflow permissions."))
    return findings

def workflow_files(root: Path) -> list[Path]:
    directory = root / ".github" / "workflows"
    if not directory.is_dir():
        return []
    return sorted(path for path in directory.iterdir()
                  if path.is_file() and path.suffix.lower() in {".yml", ".yaml"})

def scan_paths(paths: Iterable[Path]) -> list[dict]:
    results = []
    for path in paths:
        try:
            findings = scan_text(path.read_text(encoding="utf-8"))
            results.append({"path": str(path), "findings": [asdict(item) for item in findings]})
        except (OSError, UnicodeError) as exc:
            results.append({"path": str(path), "error": str(exc), "findings": []})
    return results

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static checks for risky GitHub Actions workflow patterns")
    parser.add_argument("paths", nargs="*", type=Path, help="workflow files; defaults to .github/workflows")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv)
    results = scan_paths(args.paths or workflow_files(Path.cwd()))
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        total = 0
        for result in results:
            print(result["path"])
            for finding in result["findings"]:
                total += 1
                print(f"  {finding['line']}: {finding['rule']}: {finding['message']}")
            if result.get("error"):
                print(f"  error: {result['error']}")
        print(f"{total} finding(s) in {len(results)} file(s)")
    return 1 if any(item["findings"] or item.get("error") for item in results) else 0

if __name__ == "__main__":
    raise SystemExit(main())
