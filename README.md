# Publishing Package Check

An editor checks a synthetic layout, cover, and page-count metadata before sending a package to print. A failed conversion blocks page checking while the cover license still gets a verdict.

[Run and verify the demo](#run-and-verify-the-demo).

## Run and verify the demo

Use CPython 3.12.x and a POSIX shell with `mktemp` and `diff`. Verified on Linux with CPython 3.12.3. In a Bash shell, start in the repository root.
The zipapp is installed as an executable in a temporary directory, and the
demo calls it from that directory.

```bash
set -euo pipefail
project=$(pwd)
demo_dir=$(mktemp -d)
trap 'rm -rf -- "$demo_dir"' EXIT
tool="$demo_dir/publishing-package-check"
python3.12 -B -m zipapp src -p '/usr/bin/env python3.12' -o "$tool"
cd "$demo_dir"
"$tool" check "$project/examples/package.json" | diff -u "$project/examples/expected.json" -
if "$tool" check "$project/examples/failed.json" > failed.json; then exit 1; else test "$?" -eq 1; fi
diff -u "$project/examples/failed-expected.json" failed.json
cd "$project"
python3.12 -B -m unittest discover -s tests -v
```

The ready package reports three passes. The failing package reports failed conversion, blocked pages, and a passed cover license. An invalid dependency graph exits with code 2 before running checks.

## Why checks declare their inputs

Calling checks in configuration order can validate pages before conversion or skip unrelated cover checks after a failure. The [scheduler](src/checks.py) sorts producers before their consumers and makes only successful outputs available. The [CLI tests](tests/test_cli.py) cover branching failures and a graph with a cycle and a runnable check.
