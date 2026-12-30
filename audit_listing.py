"""Audit file/directory path collisions in an already saved rclone lsjson array."""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def audit(rows):
    """Return cross-kind collisions and same-kind repeats without inferring identity."""
    if not isinstance(rows, list):
        raise ValueError("expected one lsjson JSON array")
    groups = defaultdict(Counter)
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"row {index}: expected an object")
        path, is_dir = row.get("Path"), row.get("IsDir")
        if not isinstance(path, str) or type(is_dir) is not bool:
            raise ValueError(f"row {index}: expected string Path and boolean IsDir")
        groups[path]["directory" if is_dir else "file"] += 1
    mixed, same = [], []
    for path, counts in sorted(groups.items()):
        files, dirs = counts["file"], counts["directory"]
        if files and dirs:
            mixed.append({"path": path, "files": files, "directories": dirs})
        for kind in ("file", "directory"):
            if counts[kind] > 1:
                same.append({"path": path, "kind": kind, "rows": counts[kind]})
    return {
        "rows": len(rows),
        "path_only_keys": len(groups),
        "path_and_kind_keys": sum(len(counts) for counts in groups.values()),
        "mixed_kind_collisions": mixed,
        "same_kind_repeats": same,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="saved lsjson array, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.snapshot == "-":
            data = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            data = Path(args.snapshot).read_text(encoding="utf-8-sig")
        report = audit(json.loads(data))
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return int(bool(report["mixed_kind_collisions"]))


if __name__ == "__main__":
    raise SystemExit(main())
