"""Report publishing check outcomes from a JSON package."""

import argparse
import json
from pathlib import Path

from checks import run


def main():
    """Read the input package and exit according to its check outcomes."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check"])
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    try:
        results = run(json.loads(args.package.read_text(encoding="utf-8")))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(results, sort_keys=True))
    return int(any(item["status"] != "passed" for item in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
