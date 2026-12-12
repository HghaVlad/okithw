"""Compare complete analyzer output with the reviewed test false positives."""

import argparse
import difflib
from pathlib import Path
import subprocess
import sys

CHECKS = {
    "vulture": (["vulture", "src", "tests"], "vulture-with-tests.txt", 3),
    "bandit": (["bandit", "-r", "tests", "-f", "txt"], "bandit-tests.txt", 1),
}


def normalize(output: str, tool: str) -> str:
    # Bandit's timestamp changes on every run; findings are compared unchanged.
    return "\n".join(
        line.rstrip()
        for line in output.splitlines()
        if not (tool == "bandit" and line.startswith("Run started:"))
    ).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=CHECKS)
    args = parser.parse_args()
    command, baseline_file, expected_code = CHECKS[args.tool]
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", *command],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    print(f"Analyzer exit code: {result.returncode}", flush=True)
    # Vulture can keep exit code 3 even when another file failed to parse.
    diagnostics = result.stderr.splitlines()
    if args.tool == "bandit":
        diagnostics = [
            line for line in diagnostics if not line.startswith("[main]\tINFO\t")
        ]
    if any(line.strip() for line in diagnostics):
        print("Unexpected analyzer diagnostics; refusing to accept the baseline.")
        return 1
    if result.returncode != expected_code:
        print(f"Unexpected exit code; expected {expected_code} for reviewed findings.")
        return 1

    expected = normalize((root / baseline_file).read_text(encoding="utf-8"), args.tool)
    actual = normalize(result.stdout, args.tool)
    if actual != expected:
        print("Findings differ from the reviewed baseline; review the diff:")
        print(
            "\n".join(
                difflib.unified_diff(
                    expected.splitlines(),
                    actual.splitlines(),
                    fromfile=baseline_file,
                    tofile="current output",
                    lineterm="",
                )
            )
        )
        return 1

    print("Only reviewed false positives remain; baseline comparison passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
